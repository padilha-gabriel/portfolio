// About: a foto de fundo vai desfocando conforme a página rola.
(function () {
  var bg = document.querySelector(".bg-about");
  if (!bg) return;
  function update() {
    var t = Math.min(window.scrollY / (window.innerHeight * 0.6), 1);
    bg.style.filter = "blur(" + (t * 14).toFixed(1) + "px) brightness(" + (0.55 - t * 0.2).toFixed(2) + ")";
  }
  window.addEventListener("scroll", update, { passive: true });
  update();
})();
