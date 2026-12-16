# Week 6 (14 Dec – 20 Dec 2026)

Planned: Streak and badges, weekly workload, calendar (plan changed after this week's feedback, see below)

Progress check: Tuesday 15 Dec, 2:30 – 3:30 pm

## Zhi Hui
- Done: XP when a task is completed (paid once), daily XP cap of 150, levels, Sound on/off button, fireworks and chime, Delete account (needs the current password), and a Clear dates button on the trimester card.
- Problem: The trimester dates only cover the 2026 terms in `data.py`, so future students cannot pick their term. The XP and level system is too much game design for a study app.
- Next week: Move each term's dates into its own JSON file in a `terms/` folder. The student picks a term from the list or types their own dates, with no auto detect. Use 6 dates (teaching start and end, study week start and end, exam start and end) and drop the Week of Immersion. Remove XP and levels, and replace them with small study achievements (for example, tasks completed in one week, how long a task took to finish, study hours over a period).

## Kong
- Done: Exam-period weighting (exams, tests and projects count more near the end of the trimester), a reminder on the dashboard when today's journal is missing, and Delete on each past journal day.
- Problem: Top 5 focus repeats tasks that are already in the sections below. Students cannot see why the tasks come out in that order.
- Next week: Remove Top 5 focus and keep only the Overdue, Due today and Upcoming sections. Keep the `task_score` order, show a priority tag on every task, and explain the order on the page. Weekly workload bar if time allows.

## Tan
- Done: Search by keyword, filters for subject, priority, type and status, and the trimester week tag on every task card.
- Problem: Every new account gets the same 14 subjects, but each semester has different subjects, so a student in another semester or in 2027 gets the wrong list.
- Next week: Move the default subject lists into JSON files, one per programme semester (for example FCI Trimester 1, 2, 3). Link each subject to the student's trimester. On first login, ask the student to pick their trimester and then their subjects for it, and let them add their own. The task form only lists the current trimester's subjects. Change "due" to "Due" on task cards. Calendar if time allows.

## Supervisor said
- Do not hardcode the MMU calendar and do not auto detect the term. Keep each term in its own JSON file so new terms can be added later, and let students pick their term or enter their own dates.
- Trimester dates should be teaching week start and end, study week start and end, and exam week start and end. No Week of Immersion.
- Subjects are different every semester. Use default subject lists (JSON file or default rows) and let students add their own subjects for each semester.
- Focus on the study side, not game design. Drop XP and levels; small achievements are enough, like tasks completed in one week or how long a task took to finish.
- Dashboard: no Top 5 focus. Show only Overdue, Due today and Upcoming, show the priority on each task, and make the order clear to the user.
- Tasks page has no problems. Change "due" to "Due" on the cards.
- Admin page to add new terms is not needed for now.