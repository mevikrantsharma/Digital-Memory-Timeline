(function () {
    const form = document.querySelector("[data-upload-progress-form]");
    if (!form || !window.FormData || !window.XMLHttpRequest) {
        return;
    }

    const submitButton = form.querySelector("[data-upload-submit]");
    const progress = form.querySelector("[data-upload-progress]");
    const status = form.querySelector("[data-upload-status]");
    const percent = form.querySelector("[data-upload-percent]");
    const bar = form.querySelector("[data-upload-bar]");
    const message = form.querySelector("[data-upload-message]");
    const error = form.querySelector("[data-upload-error]");
    const fileInput = form.querySelector('input[type="file"][name="images"]');
    let isSubmitting = false;

    if (!submitButton || !progress || !status || !percent || !bar || !message || !error) {
        return;
    }

    function setProgress(value) {
        const safeValue = Math.max(0, Math.min(100, value));
        percent.textContent = `${safeValue}%`;
        bar.style.width = `${safeValue}%`;
    }

    function setIndeterminateState() {
        progress.classList.add("is-indeterminate");
        percent.textContent = "Uploading";
        bar.style.width = "40%";
    }

    function clearIndeterminateState() {
        progress.classList.remove("is-indeterminate");
    }

    function showProgress() {
        progress.hidden = false;
        error.hidden = true;
        error.textContent = "";
    }

    function resetSubmittingState() {
        isSubmitting = false;
        submitButton.disabled = false;
        submitButton.removeAttribute("aria-busy");
        clearIndeterminateState();
    }

    form.addEventListener("submit", function (event) {
        if (isSubmitting) {
            event.preventDefault();
            return;
        }

        if (!form.checkValidity()) {
            return;
        }

        event.preventDefault();
        isSubmitting = true;
        submitButton.disabled = true;
        submitButton.setAttribute("aria-busy", "true");
        showProgress();

        const hasFiles = fileInput && fileInput.files && fileInput.files.length > 0;
        status.textContent = hasFiles ? "Uploading photos..." : "Saving memory...";
        message.textContent = hasFiles
            ? "Keep this tab open while your photos finish uploading."
            : "Keep this tab open while your memory is being saved.";
        setProgress(0);

        const xhr = new XMLHttpRequest();
        xhr.open(form.method || "POST", form.action || window.location.href, true);
        xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
        xhr.responseType = "text";

        xhr.upload.addEventListener("loadstart", function () {
            setProgress(2);
        });

        xhr.upload.addEventListener("progress", function (progressEvent) {
            if (progressEvent.lengthComputable) {
                clearIndeterminateState();
                const uploadPercent = Math.round((progressEvent.loaded / progressEvent.total) * 100);
                setProgress(uploadPercent);
                status.textContent = "Uploading photos...";
                message.textContent = "Keep this tab open while your photos finish uploading.";
            } else {
                setIndeterminateState();
                status.textContent = hasFiles ? "Uploading photos..." : "Saving memory...";
            }
        });

        xhr.addEventListener("load", function () {
            if (xhr.status >= 200 && xhr.status < 300) {
                setProgress(100);
                const responseUrl = xhr.responseURL ? xhr.responseURL.split("#")[0] : "";
                const currentUrl = window.location.href.split("#")[0];

                if (responseUrl && responseUrl !== currentUrl) {
                    window.location.assign(responseUrl);
                    return;
                }

                document.open();
                document.write(xhr.responseText);
                document.close();
                return;
            }

            resetSubmittingState();
            progress.hidden = false;
            error.hidden = false;
            error.textContent = "Upload failed. Please try again.";
        });

        xhr.addEventListener("error", function () {
            resetSubmittingState();
            progress.hidden = false;
            error.hidden = false;
            error.textContent = "Upload failed. Check your connection and try again.";
        });

        xhr.send(new FormData(form));
    });
})();
