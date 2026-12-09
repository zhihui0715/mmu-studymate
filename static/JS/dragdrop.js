/* dragdrop.js - drag a kanban card onto another column.              [OWNER: Tan Yu Zhe] (W4)
   It only fills in and submits the hidden #move-form. The server (task_move) checks and saves,
   so the page and the database never disagree. Phones cannot drag, so cards also have ◀ ▶. */

(function () {
  var board = document.getElementById('kb');
  var form = document.getElementById('move-form');
  if (!board || !form) return;                       // not on the Tasks page (find element and stop if missing)

  // 1. pick up: remember which card
  document.addEventListener('dragstart', function (e) {                   
    var card = e.target.closest && e.target.closest('.kc');
    if (card) {
      e.dataTransfer.setData('text/plain', card.dataset.id);
      card.classList.add('dg');                      // fade the card while dragging
    }
  });

  // 2. let go anywhere: remove the highlights
  document.addEventListener('dragend', function () {
    document.querySelectorAll('.dg,.over').forEach(function (x) { x.classList.remove('dg', 'over'); });
  });

  // 3. over a column: allow the drop and highlight it
  document.addEventListener('dragover', function (e) {
    var column = e.target.closest && e.target.closest('.col');
    if (column) {
      e.preventDefault();                            // without this the browser refuses the drop
      document.querySelectorAll('.over').forEach(function (x) { x.classList.remove('over'); });
      column.classList.add('over');
    }
  });

  // 4. drop: send /tasks/<id>/move with the column name
  document.addEventListener('drop', function (e) {
    var column = e.target.closest && e.target.closest('.col');
    var id = Number(e.dataTransfer.getData('text/plain'));
    if (!column || !id) return;
    e.preventDefault();
    form.action = board.dataset.moveUrl.replace('/0/', '/' + id + '/');   // url_for gave .../0/move
    form.elements.status.value = column.dataset.col;
    form.submit();
  });
})();
