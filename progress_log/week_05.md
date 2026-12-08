# Week 5 (07 Dec – 13 Dec 2026)

Planned: Core demo works end to end

## Zhi Hui
- Done: MMU trimester tracking. The student sets the Week 1 date on the profile page, and the dashboard shows "Week N of 14", study leave and final exams.
- Problem: The trimester dates are hardcoded in `data.py`, so they go out of date whenever MMU changes its calendar. The Semester dropdown on the profile page is only a label and nothing else uses it.
- Next week: Replace the hardcoded dates with a form where the student enters their own dates (Week 1 start, teaching end, study leave, exam start, exam end). Change the table from `trimester_start` to `trimester_dates`. Remove the Semester dropdown or make the dashboard use it. Add checks in `check_mmu.py` for labels worked out from the typed dates.

## Kong
- Done: Today's focus on the dashboard. It shows the 3 open tasks with the highest `task_score`.
- Problem: The list mixes overdue tasks with today's tasks. 3 tasks is not enough, and there is no way to see the rest. When tasks have the same score, the order only comes from the database order. We never set a rule for it.
- Next week: Rename it to Top 5 focus and leave overdue tasks out of it. Split the tasks into 3 sections (Overdue, Due today, Upcoming). Each section shows 5 tasks, with a "Show all" button. Add a tie-breaker: score first, then the earlier due date, then the task created first. Add a check in `check_mmu.py` where 4 identical tasks must come out in a fixed order.

## Tan
- Done: Task cards with deadline labels (due today, due in N days, overdue).
- Problem: Cards only show the due date. You can't see when a task was created or last changed.
- Next week: Add `created_at` and `updated_at` columns to the tasks table. Set `updated_at` on every edit and status change. Show both on each card. Decide what to do with tasks that already exist. Add a check that `updated_at` changes after an edit.

## Supervisor said
- Trimester tracking on the profile page is a bit unusual, but OK, since the dashboard shows it too.
- Don't hardcode the MMU calendar dates. Either use a file of dates for each term, or let students type their own trimester dates.
- Explain the purpose of the Semester dropdown on the profile page, or remove it.
- Change Today's focus to a top list. Keep overdue tasks out of it and show tasks in separate sections, with a "Show all" button.
- What order do tasks come out in when everything is the same (priority, weight, type)? We need a clear rule.
- Task cards should show when the task was created and when it was last updated, as well as the due date.