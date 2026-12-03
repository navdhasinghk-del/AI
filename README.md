AI Oral Examiner

By Nawadha Singh

Live App: https://ai-nine-sepia-90.vercel.app/
Demo Video: https://youtube.com/shorts/97N4nUs0J9s?si=qlYetmPAUWFXk2wP

About the Project

Self-learners often watch YouTube videos to learn, but there is usually nobody around to take an oral test or they have to make questions for themselves. AI Oral Examiner solves this by turning any YouTube video into an interactive viva where learners can answer questions using their microphone.

How It Works

1. Paste any YouTube video link and click Analyse Video.
2. Get a quick summary of what the video covers along with conceptual questions.
3. Click Record Answer, speak your answer through the microphone, and submit.
4. Receive an instant score out of 10 along with feedback on weak areas, improvements, and an ideal answer.

Built With Kiro

This project was planned, structured, and built using Kiro from start to finish. Using Kiro's spec-driven workflow, the project moved through clear requirements, system design, and implementation tasks (organized under .kiro/specs/ai-oral-examiner with requirements.md, design.md, and tasks.md) to turn the idea into a working product.

Key Highlights

Instant Web Access: Originally designed as an application workflow, this version is deployed directly on the web so judges and testers can try it immediately in the browser without downloading or installing anything.

No Login or Sign-Up: Kept completely open without authentication barriers so evaluation and testing take just a few seconds.

3 Questions for Fast Evaluation: Currently set to 3 questions on purpose so checking a full viva session stays quick and smooth, while the system can easily scale to unlimited questions.

Dynamic Questions, Not Fixed: Questions are generated fresh for each session instead of repeating fixed hardcoded prompts every time.

Real Oral Evaluation: Beyond just generating questions, the system listens to spoken answers via microphone, evaluates understanding, and gives actionable feedback.

Smart Fallback Support: Even if a YouTube video does not have captions enabled, the app still analyses the video details so testing never gets stuck.

Independent Builder and Accessibility Note

Built independently by Nawadha Singh, a self-taught developer who learned programming without formal coaching and started building full-stack projects from scratch in 2026. Developed with visual accessibility needs in mind, and screen recording for the demo was done with assistance so evaluators can clearly see the end-to-end flow.