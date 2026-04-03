window.addEventListener("load", () => {
    if (!("serviceWorker" in navigator)) {
        return;
    }

    navigator.serviceWorker.register("/service-worker.js", { scope: "/" }).catch(() => {
        // Ignore registration failures so the core app still works.
    });
});
