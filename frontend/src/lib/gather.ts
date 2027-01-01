/**
 * Runs before the data of the page arrives. Next.js sends it in many small pieces, and React loses its place when a missing
 * piece comes in while it is taking over the page: it then throws the page away and draws it again (error 418). So the pieces
 * are kept until the page is complete, or, where a slow list is still on its way, until nothing has come for 400 ms.
 * All of it must be handed over before Next.js closes the page, or the page stays blank. Next.js may start after the page is
 * complete but before DOMContentLoaded, and then closes early: hence "readystatechange", and the check when it takes over.
 */
export const GATHER = `try{(function(){var a=self.__next_f=self.__next_f||[],q=[],to,t;function go(){clearTimeout(t);q.splice(0).forEach(function(x){to?to(x):Array.prototype.push.call(a,x)})}Object.defineProperty(a,"push",{configurable:true,get:function(){return function(x){q.push(x);clearTimeout(t);if(document.readyState=="loading")t=setTimeout(go,400);else go();return q.length}},set:function(f){to=f;if(document.readyState!="loading")go()}});document.addEventListener("readystatechange",go)})()}catch(e){}`;
