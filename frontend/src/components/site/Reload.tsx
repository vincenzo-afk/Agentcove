"use client";

/** Asks for the page under an address nobody has asked for yet, so that no stored copy of the failure answers. */
function again() {
  const to = new URL(window.location.href);
  to.searchParams.set("again", Date.now().toString(36));
  window.location.replace(to);
}

export function Reload() {
  return (
    <button type="button" className="s-btn" onClick={again}>
      Try again
    </button>
  );
}
