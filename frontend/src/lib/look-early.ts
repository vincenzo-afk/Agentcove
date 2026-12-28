/** The settings a visitor can choose, usual one first. Apart from look.ts so that the server can read it too. */
export const LOOK_KEY = "oan.look.v1";
export const CHOICES = {
  theme: ["dark", "light", "auto"],
  size: ["normal", "large", "huge"],
  space: ["normal", "tight"],
  list: ["cards", "rows"],
  motion: ["full", "calm"],
  cursor: ["ours", "plain"],
} as const;

/**
 * Runs before the first paint, so nobody sees the wrong colours flash by.
 * It does what `paint` in look.ts does, for a page whose scripts have not arrived yet.
 */
export const EARLY = `try{var l=JSON.parse(localStorage.getItem("${LOOK_KEY}")||"null")||{},c=${JSON.stringify(CHOICES)},d=document.documentElement.dataset;for(var k in c){if(k!="theme"&&c[k].indexOf(l[k])>0)d[k]=l[k]}if(l.theme=="light"||l.theme=="auto"&&matchMedia("(prefers-color-scheme: light)").matches)d.theme="light"}catch(e){}`;
