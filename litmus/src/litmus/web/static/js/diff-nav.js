/**
 * diff-nav.js — Keyboard navigation for the diff component (R25 §8.7).
 *
 * "Jump to next change" progressive enhancement:
 *   - Listens for the "next-change" button click (or accesskey=n / Alt+n).
 *   - Moves focus to the next .diff-add or .diff-del element.
 *   - Degrades gracefully: if JS is unavailable the button still appears in
 *     the markup (declared via accesskey + aria-keyshortcuts), so keyboard
 *     users can discover the control; focus movement just won't fire.
 *
 * No scroll-position or dwell-time enable conditions (R25 §8.7 constraint).
 */

(function () {
  "use strict";

  /**
   * Move focus to the next changed diff line after `currentEl`.
   * Wraps around to the first changed line if none follows.
   *
   * @param {HTMLElement} containerEl - .diff-container root
   * @param {HTMLElement|null} currentEl - element that currently has focus
   */
  function jumpToNextChange(containerEl, currentEl) {
    const changedLines = Array.from(
      containerEl.querySelectorAll(".diff-add, .diff-del"),
    );
    if (changedLines.length === 0) return;

    let nextIndex = 0;
    if (currentEl) {
      const idx = changedLines.findIndex(
        (el) => el.contains(currentEl) || el === currentEl,
      );
      if (idx !== -1) {
        nextIndex = (idx + 1) % changedLines.length;
      }
    }

    const target = changedLines[nextIndex];
    // Make focusable if not already
    if (!target.hasAttribute("tabindex")) {
      target.setAttribute("tabindex", "-1");
    }
    target.focus();
  }

  /**
   * Wire up all .diff-container elements on the page.
   */
  function init() {
    document.querySelectorAll(".diff-container").forEach(function (container) {
      const btn = container.querySelector("[data-action='next-change']");
      if (!btn) return;

      btn.addEventListener("click", function () {
        const focused = document.activeElement;
        jumpToNextChange(container, focused);
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
