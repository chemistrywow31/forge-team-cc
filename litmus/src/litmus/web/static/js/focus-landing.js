/**
 * focus-landing.js — progressive enhancement for htmx swap focus landing (R25 §8.7).
 *
 * After each htmx swap (htmx:afterSettle), move keyboard focus to the element
 * identified by data-focus-target on the swapped container, so keyboard and AT
 * users land predictably on fresh content.
 *
 * Degrades gracefully: if htmx is absent or the target element is missing, no
 * error is raised and page behaviour is unchanged.
 */
(function () {
  "use strict";

  /**
   * Move focus to the element referenced by data-focus-target.
   * @param {Element} container - the element that was swapped in.
   */
  function landFocus(container) {
    var targetId = container.getAttribute("data-focus-target");
    if (!targetId) return;
    var target = document.getElementById(targetId) || container;
    if (target && typeof target.focus === "function") {
      if (!target.hasAttribute("tabindex")) {
        target.setAttribute("tabindex", "-1");
      }
      target.focus({ preventScroll: false });
    }
  }

  // Bind to htmx afterSettle — fires after DOM is stable.
  document.body.addEventListener("htmx:afterSettle", function (evt) {
    var el = evt.detail && evt.detail.elt;
    if (el) {
      landFocus(el);
    }
  });
})();
