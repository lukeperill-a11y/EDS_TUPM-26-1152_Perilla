// Disable submit buttons while the (slow) analysis runs; no data handling here.
document.querySelectorAll('form[data-busy]').forEach(function (f) {
  f.addEventListener('submit', function () {
    var b = f.querySelector('button[type=submit]');
    if (b) { b.disabled = true; b.textContent = f.getAttribute('data-busy'); }
  });
});
