// jsdom does not implement the browser's modal top layer. Real focus trapping
// is checked separately in the browser; these stubs only model open/close.
HTMLDialogElement.prototype.showModal = function (): void {
  this.setAttribute("open", "");
};
HTMLDialogElement.prototype.close = function (): void {
  this.removeAttribute("open");
};
