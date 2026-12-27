document.documentElement.classList.add('js');
const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && e.target.classList.add('in')), { threshold: 0.12 });
document.querySelectorAll('.rv').forEach((el) => io.observe(el));
const line = document.querySelector('.mline');
if (line) addEventListener('scroll', () => {
  const h = document.documentElement.scrollHeight - innerHeight;
  line.style.setProperty('--p', h > 0 ? Math.min(1, scrollY / h) : 0);
}, { passive: true });
addEventListener('message', (e) => {
  if (e.data && typeof e.data.motion === 'boolean') document.documentElement.dataset.motion = e.data.motion ? '1' : '0';
  if (e.data && e.data.replay) { document.querySelectorAll('.rv').forEach((el) => el.classList.remove('in')); document.querySelectorAll('.rv').forEach((el) => io.observe(el)); scrollTo(0, 0); }
});
