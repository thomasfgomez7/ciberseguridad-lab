// Comportamiento del cliente. Sin código inline ni eval: la CSP solo permite scripts de /static.
(function () {
  "use strict";
  var MERMAID = "/static/vendor/mermaid-12.4.1.min.js";
  var raiz = document.documentElement;

  // --- Tema claro/oscuro ---------------------------------------------------------
  function temaActual() { return raiz.getAttribute("data-tema") === "oscuro" ? "oscuro" : "claro"; }
  function aplicarTema(tema, guardar) {
    raiz.setAttribute("data-tema", tema);
    if (guardar) { try { localStorage.setItem("tema", tema); } catch (e) { /* sin almacenamiento */ } }
    redibujarMermaid();
  }
  document.addEventListener("click", function (ev) {
    if (ev.target.closest("#boton-tema")) aplicarTema(temaActual() === "oscuro" ? "claro" : "oscuro", true);
  });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (ev) {
    var guardado = null;
    try { guardado = localStorage.getItem("tema"); } catch (e) { /* idem */ }
    if (!guardado) aplicarTema(ev.matches ? "oscuro" : "claro", false);
  });

  // --- Mermaid: se carga solo si la página tiene diagramas -----------------------
  var cargando = null;
  // Un encabezado con id="mermaid" crea window.mermaid como elemento del DOM: se comprueba la API.
  function mermaidListo() { return window.mermaid && typeof window.mermaid.initialize === "function"; }
  function cargarMermaid() {
    if (mermaidListo()) return Promise.resolve(window.mermaid);
    if (!cargando) {
      cargando = new Promise(function (ok, error) {
        var s = document.createElement("script");
        s.src = MERMAID;
        s.onload = function () { ok(window.mermaid); };
        s.onerror = error;
        document.head.appendChild(s);
      });
    }
    return cargando;
  }
  function dibujarMermaid(contenedor) {
    var nodos = Array.prototype.slice.call((contenedor || document).querySelectorAll("pre.mermaid:not([data-procesado])"));
    if (!nodos.length) return;
    nodos.forEach(function (n) { if (!n.dataset.fuente) n.dataset.fuente = n.textContent; });
    cargarMermaid().then(function (mermaid) {
      // securityLevel "strict": Mermaid sanitiza las etiquetas y desactiva los clics con JS.
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict",
                           theme: temaActual() === "oscuro" ? "dark" : "default" });
      return mermaid.run({ nodes: nodos, suppressErrors: true });
    }).catch(function () {
      nodos.forEach(function (n) { n.classList.add("mermaid-error"); });
    });
  }
  function redibujarMermaid() {
    var nodos = document.querySelectorAll("pre.mermaid[data-fuente]");
    if (!nodos.length) return;
    nodos.forEach(function (n) { n.removeAttribute("data-processed"); n.removeAttribute("data-procesado"); n.textContent = n.dataset.fuente; });
    dibujarMermaid(document);
  }

  // --- Formularios -----------------------------------------------------------------
  document.addEventListener("change", function (ev) {
    if (ev.target.matches("select.auto-enviar") && ev.target.form) ev.target.form.submit();
  });
  // htmx no reemplaza el contenido ante 4xx/5xx: mostramos el motivo junto al formulario.
  document.addEventListener("htmx:responseError", function (ev) {
    var form = ev.detail.elt && ev.detail.elt.closest("form");
    var destino = form && form.querySelector(".error-form");
    var texto = ev.detail.xhr.status === 403 ? "Rechazado (CSRF). Recargá la página e intentá de nuevo."
              : (ev.detail.xhr.responseText || "Error " + ev.detail.xhr.status).slice(0, 300);
    if (destino) destino.textContent = texto; else window.alert(texto);
  });
  document.addEventListener("htmx:sendError", function () { window.alert("No se pudo conectar con la web local. ¿Sigue corriendo make ui?"); });

  // --- Inicio y contenido nuevo de htmx ------------------------------------------
  document.addEventListener("DOMContentLoaded", function () { dibujarMermaid(document); });
  document.addEventListener("htmx:afterSettle", function (ev) { dibujarMermaid(ev.detail.elt); });
})();
