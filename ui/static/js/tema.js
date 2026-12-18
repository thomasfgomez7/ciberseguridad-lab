// Se carga en <head> sin defer para fijar el tema antes de pintar (evita el destello claro).
(function () {
  var guardado = null;
  try { guardado = localStorage.getItem("tema"); } catch (e) { /* almacenamiento bloqueado */ }
  var oscuro = guardado ? guardado === "oscuro" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.setAttribute("data-tema", oscuro ? "oscuro" : "claro");
})();
