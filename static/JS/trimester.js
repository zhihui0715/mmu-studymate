/* trimester.js - helpers on the Profile trimester form.          [OWNER: Zhi Hui] (W4)
   Only shows a hint before saving (JS rule: minor feedback). The real week is worked out
   in Python (game.trimester_status) after the form is saved.
   After W4 feedback: picking an MMU term fills in all 4 date boxes. */

(function () {
  var pick = document.getElementById('term-pick');
  var box = document.getElementById('term-start');
  var preview = document.getElementById('term-preview');
  if (!pick || !box || !preview) return;             // not on the Profile page
  var form = box.form;

  // '2026-11-09' -> a day number, so two dates can be subtracted
  function toDay(text) {
    var p = text.split('-');
    return Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000;
  }

  // the line under the date boxes: "With these dates, today is Week 4 of 14."
  function showWeek() {
    var end = form.elements.teach_end.value;
    if (!box.value || !end) { preview.textContent = ''; return; }
    var weeks = Math.floor((toDay(end) - toDay(box.value) + 7) / 7);
    var week = Math.floor((toDay(box.dataset.today) - toDay(box.value)) / 7) + 1;
    if (week < 1) preview.textContent = 'With these dates, Week 1 has not started yet.';
    else if (week > weeks) preview.textContent = 'With these dates, teaching has ended.';
    else preview.textContent = 'With these dates, today is Week ' + week + ' of ' + weeks + '.';
  }

  // picking a term fills in its 4 dates (the student can still change them)
  pick.addEventListener('change', function () {
    var chosen = pick.options[pick.selectedIndex];
    ['start', 'teach_end', 'exam_start', 'exam_end'].forEach(function (name) {
      if (chosen.dataset[name]) form.elements[name].value = chosen.dataset[name];
    });
    showWeek();
  });
  box.addEventListener('input', showWeek);
  form.elements.teach_end.addEventListener('input', showWeek);
  showWeek();
})();
