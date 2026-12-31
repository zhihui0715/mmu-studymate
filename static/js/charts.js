/* charts.js - draws the Insights charts with Chart.js.            [OWNER: Kong Fu Sheng] (W7)
   Only draws. Every number is worked out in Python and put in data-* attributes on the <canvas>. */

(function () {
  if (!window.Chart) {               // Chart.js did not load (no internet): the numbers are still in the text
    document.querySelectorAll('canvas[data-chart]').forEach(function (c) { c.hidden = true; });
    return;
  }
  var accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  var text = getComputedStyle(document.body).color;

  document.querySelectorAll('canvas[data-chart]').forEach(function (canvas) {
    var d = canvas.dataset;
    var values = JSON.parse(d.values);
    // data-last: the last bar (this week) is solid, the past weeks are lighter
    var colors = values.map(function (_, i) { return d.last && i < values.length - 1 ? accent + '66' : accent; });
    var sets = [{
      label: d.name, data: values, backgroundColor: d.chart === 'bar' ? colors : accent, borderColor: accent,
      borderRadius: 6, maxBarThickness: 60, tension: 0.3, pointRadius: 5,
      spanGaps: true, order: 2,      // spanGaps: a week with no entries (null) does not break the line
    }];
    if (d.line) {                    // the "your usual" line
      sets.push({
        type: 'line', label: d.lineName, data: values.map(function () { return Number(d.line); }),
        borderColor: '#f5a623', borderDash: [6, 4], borderWidth: 2, pointRadius: 0, order: 1,
      });
    }
    new Chart(canvas, {
      type: d.chart,
      data: { labels: JSON.parse(d.labels), datasets: sets },
      options: {
        aspectRatio: window.innerWidth < 600 ? 1.5 : 2.8,   // taller on a phone
        plugins: { legend: { display: Boolean(d.line), labels: { color: text } } },
        scales: {
          x: { ticks: { color: text }, grid: { display: false } },
          y: { beginAtZero: !d.min, min: d.min ? Number(d.min) : undefined, max: d.max ? Number(d.max) : undefined,
               ticks: { color: text, stepSize: d.step ? Number(d.step) : undefined } },   // data-step=1: whole tasks
        },
      },
    });
  });
})();
