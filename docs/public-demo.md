# TaskFlow public demo

The ordinary local API and Compose stack are unchanged by default. The public
demo is an opt-in deployment for disposable, anonymous test jobs. **Do not use
the public overlay against personal TaskFlow data or an existing Compose
project.** Use a new checkout, new project name and fresh DB/storage volumes.

## Demo behavior

- Each browser receives a signed, Secure, HttpOnly, SameSite=Strict anonymous
  session cookie. No accounts or shared user dashboard. Reads and result
  downloads are scoped to the session owner. The session lasts 24 hours.
- Uploads: PNG/JPEG only, 4 images per job, 3 MiB per image, 10 MiB combined,
  max 4 million pixels per image. A sample job generates three original
  geometric images automatically. One upload is validated at a time per
  API process; deploy one API process and one worker on the micro VM.
- A session can have one active job and submit eight jobs per rolling hour.
  Across all sessions, at most four active and forty submitted jobs per
  rolling hour. PostgreSQL serializes admission, so parallel requests cannot
  bypass these queue limits. These are admission quotas, not proof of identity;
  clearing cookies creates a new anonymous session. Global caps still apply.
- Jobs become inaccessible one hour after submission. The API periodically
  deletes expired pending/terminal jobs and their shared input/output files.
  Running jobs are cleaned up after finishing or lease recovery; stale orphan
  directories are swept after two hours. Cleanup is best-effort and needs the
  API and database to be available. The demo uses temporary container storage
  for processing and download archives. The demo is not a storage service:
  do not upload sensitive or personal images.
- No public API documentation. The frontend proxy limits request body size,
  connection count and aggregate request rate. These are basic resource and
  abuse controls on a small demo, not a production DDoS/security guarantee.

## Deployment checklist (after CI passes)

1. Create a new checkout of the tested release on the VM. Do not copy the
   developer's local image directories, .env, credentials or Docker volumes.
2. In that new directory create a private .env with a new random PostgreSQL
   password and a new random TASKFLOW_DEMO_SECRET (e.g. 32 random bytes as hex).
   Set both released backend/frontend image tags; don't reuse the old database.
3. The old demo stack and new public stack both bind the same loopback ports.
   Stop the old VM stack without removing its volumes before starting the new
   one. Do not stop a developer's local stack.
4. With the tested images already pulled, run:

       docker compose -p taskflow-public -f compose.yaml -f compose.demo.yaml up -d --no-build --pull never --scale worker=1

   Confirm that the API and frontend are bound only to loopback, not exposed
   directly to the internet.
5. For the actual public link, separately configure an HTTPS reverse proxy
   using a verified DNS name and valid certificate. Keep the database,
   backend port 8000 and frontend port 8080 inaccessible from the internet.
   Only the HTTPS reverse proxy should be publicly reachable, with SSH
   restricted as appropriate. Do not disable the Secure cookie for testing.
6. Test with two genuinely separate browser profiles or an incognito window:
   submit sample and uploaded-image jobs, download results only in the
   originating session, and confirm cross-session IDs return 404. Verify the
   expiry cleanup, resource consumption, firewall and HTTPS before sharing.
   If memory pressure or errors occur, disable public access until resolved.

## Tests

Existing local tests and Docker smoke tests remain in CI. New PostgreSQL
integration tests cover owner isolation, expiry, atomic admission, uploaded
images and downloads. A separate Docker CI job exercises the demo overlay
with real PostgreSQL, worker and frontend proxy. Its private HTTP runner
explicitly forwards the Secure cookie; browser/HTTPS validation is still
required on the actual deployment.
