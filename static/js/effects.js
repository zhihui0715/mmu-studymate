/* effects.js - small browser effects.                              [OWNER: Zhi Hui]
   W3: hides the pop-up message after 2 seconds.
   W5: completion chime and fireworks. Python asks for them by putting data-bursts and data-chime
   on <body> (helpers.reward_effects -> base.html), so they play once after a task is finished.
   Nothing here changes your data. */

(function () {
  // Soft completion sound made with the Web Audio API (no audio file needed). Only if Sound is on.
  function playChime() {
    if (document.body.dataset.sound !== '1') return;
    try {
      var audio = new (window.AudioContext || window.webkitAudioContext)();
      var oscillator = audio.createOscillator();     // makes the tone
      var volume = audio.createGain();               // controls how loud
      oscillator.type = 'sine';                      // wave type: 'sine' (soft), 'triangle', 'square', 'sawtooth'
      oscillator.frequency.setValueAtTime(660, audio.currentTime);
      oscillator.frequency.setValueAtTime(880, audio.currentTime + 0.12);   // second, higher note
      volume.gain.setValueAtTime(0.07, audio.currentTime);
      volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.4);   // fade out
      oscillator.connect(volume);
      volume.connect(audio.destination);
      oscillator.start();
      oscillator.stop(audio.currentTime + 0.4);
    } catch (error) {
      // no sound support: ignore
    }
  }

  // Fireworks: a full-screen <canvas> with small square particles that fade out in about 1.3 seconds.
  // Skipped if the user's device asks for reduced motion.
  function fireworks(x, y, bursts) {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    var canvas = document.createElement('canvas');
    canvas.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:40';
    canvas.width = innerWidth;
    canvas.height = innerHeight;
    document.body.appendChild(canvas);

    var pen = canvas.getContext('2d');
    var accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
    var colors = [accent, '#FFD166', '#FF7EB6', '#4DC3FF', '#fff'];
    var particles = [];

    for (var b = 0; b < bursts; b++) {
      // the first burst is in the middle, extra bursts appear around it
      var burstX = b ? x + (Math.random() - 0.5) * 260 : x;
      var burstY = b ? y - Math.random() * 140 : y;
      for (var i = 0; i < 46; i++) {
        var angle = Math.random() * 6.283;            // any direction (2 x pi)
        var speed = 2 + Math.random() * 5;
        particles.push({
          x: burstX, y: burstY,
          vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
          life: 1, color: colors[i % 5],
        });
      }
    }

    var startTime = performance.now();

    function animate(now) {
      pen.clearRect(0, 0, canvas.width, canvas.height);
      particles.forEach(function (p) {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.12;     // gravity
        p.vx *= 0.985;    // air drag
        p.life -= 0.016;
        pen.globalAlpha = Math.max(0, p.life);
        pen.fillStyle = p.color;
        pen.fillRect(p.x, p.y, 4, 4);
      });
      if (now - startTime < 1300) requestAnimationFrame(animate);
      else canvas.remove();
    }
    animate(startTime);
  }

  // Pop-up messages (flash() in Python, <div class="toast"> in base.html) disappear after 2 seconds.
  document.querySelectorAll('.toast').forEach(function (box) {
    setTimeout(function () {
      box.remove();
    }, 2000);
  });

  // W5: the server asked for effects (a task was finished)
  var bursts = Number(document.body.dataset.bursts || 0);
  if (bursts) {
    if (document.body.dataset.chime === '1') playChime();
    fireworks(innerWidth / 2, innerHeight / 3, bursts);
  }
})();
