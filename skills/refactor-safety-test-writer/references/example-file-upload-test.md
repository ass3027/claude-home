# Reference: a refactor safety net for a file-upload feature

A fully-worked, annotated example of the discipline applied to a **file-save
feature** before extracting a shared storage component. The stack is Spring Boot +
MockMvc + MyBatis + a real test database, but read it for the *pattern*, not the
framework — the same shape applies to a Django view writing to S3, an Express
handler writing to disk, a Rails uploader, etc.

> **Table of contents**
> 1. The assertion shapes that matter (round-trip, lifecycle, boundary)
> 2. Annotated test — logo upload (save + overwrite-deletes-old)
> 3. Annotated test — attachment round-trip + boundary/error path
> 4. Why each piece is there (the reusable checklist)
> 5. When expected ≠ actual: a worked decision

---

## 1. The assertion shapes that matter

For a save feature, three shapes give the most protection *and* the most
verification value:

- **Round-trip**: upload through the public API, then download through the public
  API, assert the bytes are byte-for-byte identical. This pins the *writer↔reader
  contract* — the thing most likely to silently drift when you extract a shared
  `FileStorageService` — and simultaneously verifies the feature actually works.

- **Observable lifecycle side effect**: e.g. "re-uploading a logo deletes the
  previous file." A consumer-observable effect that a refactor can accidentally
  drop, and that *should* happen for the feature to be correct.

- **Boundary / error path**: e.g. "downloading an unknown id returns 404." A
  refactor changes error handling as easily as the happy path. Assert the
  **correct** boundary behavior — if the current code does something else, that's a
  finding to confirm with the user, not something to pin as-is.

---

## 2. Annotated test — logo upload

```java
/**
 * Pre-refactor safety net for SetSitePropertiesService.saveLogo().
 *
 * Verifies the CORRECT behavior of logo upload: the file is stored under
 * documentDir/yyyyMMdd/logo/, its bytes survive intact, metadata is recorded, and
 * re-upload deletes the previous file. Written before the FileStorageService
 * extraction — after the refactor, a red here means a behavior change to investigate.
 *
 * NOTE: @Transactional rolls back the DB rows but NOT the file written to disk —
 * so we clean the disk file ourselves in tearDown. (Gotcha in SKILL.md.)
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")     // a dedicated test profile/DB — match the project's setup
@Transactional
class SetSitePropertiesLogoTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private SetSitePropertiesMapper setSitePropertiesMapper;
    @Autowired private AppProperties appProperties;

    private final List<Path> filesToClean = new ArrayList<>();

    @BeforeEach
    void setUp() {
        // Reuse the project's existing fixture helper instead of hand-rolling a user.
        AuthTestFixtures.createAdminUser(/* ... */);
    }

    @AfterEach
    void tearDown() {
        // Explicit disk cleanup — the DB rollback does not touch these.
        for (Path p : filesToClean) {
            try { Files.deleteIfExists(p); } catch (Exception ignored) {}
        }
        AuthTestFixtures.cleanupUser(/* ... */);
    }

    @Test
    void uploadLogo_storesFileUnderDateLogoDir_andRecordsDbMetadata() throws Exception {
        String token = login();
        byte[] logoBytes = "PNG-LOGO-BYTES".getBytes(StandardCharsets.UTF_8);

        mockMvc.perform(authorize(
                        multipart("/api/site-properties/logo/upload")
                                .file(new MockMultipartFile("logoFile", "logo.png", "image/png", logoBytes)),
                        token))
                .andExpect(status().isOk());

        SetSitePropertiesDTO.LogoDTO saved = setSitePropertiesMapper.getLogo();
        Path savedPath = Path.of(saved.getLogoPath());
        filesToClean.add(savedPath);   // register for cleanup the moment we know the path

        // HIGHEST-FIDELITY: the stored bytes equal the uploaded bytes. Not "a file
        // exists" — the actual content round-trips. This is correct behavior AND a
        // regression net in one assertion.
        assertArrayEquals(logoBytes, Files.readAllBytes(savedPath));

        // Derive the volatile date part the SAME WAY the code does — don't hardcode
        // today's date (flakiness gotcha).
        Path expectedDir = Path.of(appProperties.getFile().getDocumentDir())
                .resolve(today()).resolve("logo");
        assertEquals(expectedDir.normalize(), savedPath.getParent().normalize());

        // Metadata the feature is supposed to record.
        assertEquals("logo.png", saved.getLogoName());
        assertEquals("png", saved.getLogoExt());
        assertEquals(logoBytes.length, saved.getLogoSize());
    }

    @Test
    void uploadLogo_reUpload_deletesPreviousLogoFile() throws Exception {
        String token = login();

        upload(token, "first.png", "FIRST-LOGO");
        Path firstPath = Path.of(setSitePropertiesMapper.getLogo().getLogoPath());
        filesToClean.add(firstPath);
        assertTrue(Files.exists(firstPath));

        upload(token, "second.png", "SECOND-LOGO");
        Path secondPath = Path.of(setSitePropertiesMapper.getLogo().getLogoPath());
        filesToClean.add(secondPath);

        // Correct lifecycle behavior: the old file must be gone.
        assertFalse(Files.exists(firstPath), "Previous logo must be deleted on re-upload");
        assertTrue(Files.exists(secondPath));
    }
}
```

---

## 3. Annotated test — attachment round-trip + boundary path

```java
/**
 * Pre-refactor safety net for the attachment upload→download path.
 * Verifies correct behavior: uploaded bytes are served back unchanged, and an
 * unknown id returns 404. Written before extracting FileStorageService.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class UtilControllerFileTest {

    @Test
    void downloadAttachment_byDocId_returnsOriginallyUploadedBytes() throws Exception {
        String token = login();
        byte[] pdfBytes = "PDF-BYTES".getBytes(StandardCharsets.UTF_8);

        // WRITE through the public API.
        String exptId = performCreateWithAttachment(token, "doc.pdf", "application/pdf", pdfBytes);

        // Look up the generated id the way a consumer would (don't assume it).
        Integer docId = requestExportListMapper.getAttachmentsByExptId(exptId)
                .stream().findFirst().map(AttachmentListDTO::getDocId).orElseThrow();

        // READ back through the public API — the round trip is correct behavior + net.
        byte[] served = fetchBytes(token, "/api/util/file/download/attachment/" + docId);
        assertArrayEquals(pdfBytes, served);
    }

    @Test
    void downloadAttachment_unknownDocId_returnsNotFound() throws Exception {
        // BOUNDARY: an unknown id SHOULD be a 404. Assert the correct behavior.
        // If the code instead returned 200/empty, that's a finding to confirm with
        // the user (bug vs. intended) — not something to silently pin.
        mockMvc.perform(authorize(get("/api/util/file/download/attachment/999999999"), token))
                .andExpect(status().isNotFound());
    }

    @AfterEach
    void tearDown() throws Exception {
        // Disk written by the create call is NOT rolled back — delete the expt folder
        // explicitly, then clean DB rows + the test user.
        cleanupAttachmentDir(createdExptId);
        // ... delete child rows then parent ...
    }
}
```

---

## 4. Why each piece is there — reusable checklist

| Piece | Why it matters for a pre-refactor safety net |
|---|---|
| Doc comment naming the refactor + how to read a red | Tells future-you that a post-refactor red == behavior change to investigate. |
| `assertArrayEquals` on real bytes | Highest-fidelity. Survives renames/path changes; only goes red if *behavior* changes. Verifies correctness and guards regressions at once. |
| Write-API → read-API round trip | Pins the writer↔reader contract — what extraction of a shared component most easily breaks. |
| Asserting **correct** boundary behavior (unknown id → 404) | Refactors change error handling too; and a wrong current boundary is a bug worth catching. |
| Deriving date/UUID the way the code does; lookup by key not position | Avoids flakiness from `now()`/random/unordered queries. A flaky net gets ignored. |
| Explicit disk cleanup in `tearDown` | DB rollback (`@Transactional`) does NOT undo filesystem writes. Without this, runs leak files → false greens/reds. |
| Reusing `AuthTestFixtures` | Matches project conventions; less code to maintain. |
| Ran the tests and reported honestly | The whole point. An unrun net protects nothing; a buried red wastes the verification. |

---

## 5. When expected ≠ actual: a worked decision

Suppose, while writing the boundary test above, you find that
`/api/util/file/download/attachment/{unknownId}` currently returns **HTTP 200 with an
empty body**, not 404.

Do **not** write `.andExpect(status().isOk())` just to get green — that pins a likely
bug as if it were correct and throws away the verification value. Instead, stop and
ask the user:

> "Downloading an unknown attachment id currently returns **200 with an empty
> body**. I'd expect **404 Not Found**, since the resource doesn't exist and callers
> can't distinguish 'missing' from 'empty file'. Is the current 200 a bug we should
> fix, or is there a reason it's intentional?"

- If the user says **it's a bug** → assert 404 (the correct behavior). The test is
  red now; that red is the bug, and fixing it is part of (or precedes) the refactor.
- If the user says **it's intentional** (e.g. a client contract depends on 200) →
  assert 200 *with a comment explaining why*, so the next reader doesn't mistake it
  for an oversight.

Either way the resolution is explicit and recorded — the PASS/FAIL of the finalized
test carries the decision, with no separate side-channel report.
