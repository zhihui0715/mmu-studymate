/* trimester.js - live preview on the Profile trimester form.          [OWNER: Zhi Hui] (W4)
   Only shows a hint before saving (JS rule: minor feedback). The real week is worked out
   in Python (game.trimester_status) after the form is saved. */

(function () {
  var pick = document.getElementById('term-pick');
  var box = document.getElementById('term-start');
  var preview = document.getElementById('term-preview');
  if (!pick || !box || !preview) return;             // not on the Profile page

  // '2026-11-09' -> a day number, so two dates can be subtracted
  function toDay(text) {
    var p = text.split('-');
    return Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000;
  }

  // the line under the date box: "With this date, today is Week 4."
  function showWeek() {
    if (!box.value) { preview.textContent = ''; return; }
    var week = Math.floor((toDay(box.dataset.today) - toDay(box.value)) / 7) + 1;
    if (week < 1) preview.textContent = 'With this date, Week 1 has not started yet.';
    else if (week > 14) preview.textContent = 'With this date, today is after the 14 teaching weeks.';
    else preview.textContent = 'With this date, today is Week ' + week + '.';
  }

  // picking a term fills in its Week 1 date
  pick.addEventListener('change', function () {
    var chosen = pick.options[pick.selectedIndex];
    if (chosen.dataset.start) box.value = chosen.dataset.start;
    showWeek();
  });
  box.addEventListener('input', showWeek);
  showWeek();
})();
