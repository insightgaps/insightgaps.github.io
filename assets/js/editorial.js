/* Progressive enhancement only; no narrative or data are gated by this file. */
(() => {
  'use strict';
  const root = document.querySelector('body.editorial');
  if (!root) return;

  const reading = document.querySelector('[data-reading-mode]');
  reading?.addEventListener('click', () => {
    const active = root.classList.toggle('reading-mode');
    reading.setAttribute('aria-pressed', String(active));
    reading.textContent = active ? 'Restore figures' : 'Reading mode';
  });

  const motion = document.querySelector('[data-motion-toggle]');
  motion?.addEventListener('click', () => {
    const active = root.classList.toggle('motion-paused');
    motion.setAttribute('aria-pressed', String(active));
    motion.textContent = active ? 'Resume motion' : 'Pause motion';
  });

  document.querySelector('[data-print]')?.addEventListener('click', () => window.print());
  document.querySelectorAll('.site-menu nav a').forEach((link) => {
    link.addEventListener('click', () => { link.closest('details')?.removeAttribute('open'); });
  });

  const current = window.location.hash;
  if (current) {
    const target = document.getElementById(decodeURIComponent(current.slice(1)));
    target?.setAttribute('tabindex', '-1');
  }
})();
