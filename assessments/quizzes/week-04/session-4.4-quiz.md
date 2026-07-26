# Session 4.4 Quiz: Packaging Large Model Artifacts

Mixed format — multiple choice, short answer, and a scenario question.
Answer key: [`session-4.4-quiz-answers.md`](../../answer-keys/week-04/session-4.4-quiz-answers.md)

---

**1. (Multiple choice)** Why do multi-gigabyte model weights baked directly into an image layer cause more than just "a bigger image"?

A. They don't — image size is the only real cost, and it's a minor one.
B. They compound into slow builds, slow pulls on every node/CI runner, wasted registry storage across image versions, and slower CI/CD cycle times overall.
C. Docker refuses to build images larger than a few hundred megabytes, so this is a hard technical limit, not a trade-off.
D. Large layers are automatically excluded from the pushed image, so registry storage is never actually affected.

---

**2. (Multiple choice)** What is the core packaging pattern recommended for large model weights?

A. Always compress the weights file with maximum compression before adding it to any image layer.
B. Bake the weights into the very first layer of the Dockerfile so they're always cached.
C. Keep weights separate from the application image, downloading or mounting them at container startup instead of including them in an image layer.
D. Split the weights file into many small image layers so each one is under 100 MB.

---

**3. (Short answer)** Explain the actual trade-off introduced by downloading or mounting model weights at container startup instead of baking them into the image — name both what you gain and what you give up.

---

**4. (Short answer)** Describe the layer-ordering discipline that keeps a baked-in weights layer from being needlessly re-uploaded every time application code changes, and explain what goes wrong if a Dockerfile gets this ordering wrong (e.g., a single `COPY . .` combining code and weights).

---

**5. (Scenario)** A startup script downloads a 4 GB model artifact from object storage before the serving process starts. Partway through, describe: (a) why a checksum verification step matters specifically at this size, and (b) what the script should do if the checksum doesn't match — and why simply proceeding to load the file anyway is a worse outcome than the download just failing loudly.

---

**6. (Multiple choice)** In the chapter's worked comparison between baking weights into the image and downloading them at startup, which factor most clearly favors the download-at-startup approach in a typical production AI-serving system?

A. Model weights update far more frequently than application code in almost every real system, so baking them in is always cheaper.
B. Model weights typically change far less often than application code, so separating them keeps routine code deploys fast and lets weight updates version independently.
C. Docker cannot cache any layer containing binary data, regardless of how the Dockerfile is structured.
D. Downloading at startup removes cold-start latency entirely, so there is no trade-off at all.
