/* Interactive Drag-and-Drop File Upload Previews */

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-dropzone]").forEach((zone) => {
    const input = zone.querySelector(".cw-file-input");
    const preview = zone.querySelector("[data-file-preview]");
    if (!input || !preview) return;

    const updatePreview = (file) => {
      if (!file) {
        preview.textContent = "No file selected";
        return;
      }
      const ext = file.name.includes(".") ? file.name.split(".").pop().toUpperCase() : "FILE";
      const kb = Math.max(1, Math.round(file.size / 1024));
      preview.textContent = `${file.name} (${ext}, ${kb} KB)`;
    };

    input.addEventListener("change", () => {
      updatePreview(input.files && input.files[0]);
    });

    zone.addEventListener("dragover", (event) => {
      event.preventDefault();
      zone.classList.add("is-dragover");
    });

    zone.addEventListener("dragleave", () => {
      zone.classList.remove("is-dragover");
    });

    zone.addEventListener("drop", () => {
      zone.classList.remove("is-dragover");
      setTimeout(() => updatePreview(input.files && input.files[0]), 20);
    });
  });
});
