/* trimester.js - helpers on the Profile trimester form.          [OWNER: Zhi Hui] (W4)
   Only shows hints before saving (JS rule: minor feedback). The real week is worked out
   in Python (game.trimester_status) after the form is saved.
   W6: typing a name that has a file in terms/ (2610, 2620, 2630) fills in its 6 dates.
   Any other name (e.g. 2710): the student types the dates.
   W6: unticking "This trimester has a study week" hides the study week boxes. */

(function () {
  var name = document.getElementById('term-name');
  var box = document.getElementById('term-start');
  var preview = document.getElementById('term-preview');
  if (!name || !box || !preview) return;             // not on the Profile page
  var form = box.form;
  var DATES = ['teach_start', 'teach_end', 'study_start', 'study_end', 'exam_start', 'exam_end'];

  // '2026-11-09' -> a day number, so two dates can be subtracted
  function toDay(text) {
    var p = text.split('-');
    return Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000;
  }

  // the line under the dates: "With these dates, today is Week 4 of 14."
  function showWeek() {
    var end = form.elements.teach_end.value;
    if (!box.value || !end) { preview.textContent = ''; return; }
    var weeks = Math.floor((toDay(end) - toDay(box.value) + 7) / 7);
    var week = Math.floor((toDay(box.dataset.today) - toDay(box.value)) / 7) + 1;
    if (week < 1) preview.textContent = 'With these dates, Week 1 has not started yet.';
    else if (week > weeks) preview.textContent = 'With these dates, teaching has ended.';
    else preview.textContent = 'With these dates, today is Week ' + week + ' of ' + weeks + '.';
  }

  // W6: show or hide the study week row to match the tick box
  var tick = document.getElementById('has-study');
  function showStudy() {
    form.querySelectorAll('.study-row').forEach(function (el) { el.hidden = !tick.checked; });
  }

  // a known MMU term (an <option> in #known-terms): copy its dates into the boxes
  name.addEventListener('input', function () {
    var known = document.querySelector('#known-terms option[value="' + CSS.escape(name.value.trim()) + '"]');
    if (!known) return;
    DATES.forEach(function (field) { form.elements[field].value = known.dataset[field]; });
    tick.checked = known.dataset.study_start !== '';   // a term file with "" study dates has no study week
    showStudy();
    showWeek();
  });
  tick.addEventListener('change', showStudy);
  showStudy();
  box.addEventListener('input', showWeek);
  form.elements.teach_end.addEventListener('input', showWeek);
  showWeek();
})();
