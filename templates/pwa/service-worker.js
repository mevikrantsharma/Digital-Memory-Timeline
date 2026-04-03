{% load static %}
const CACHE_VERSION = "dmt-v5";
const STATIC_CACHE = `${CACHE_VERSION}-static`;
const PAGE_CACHE = `${CACHE_VERSION}-pages`;
const APP_SHELL = [
    "{% url 'offline' %}",
    "{% static 'css/styles.css' %}",
    "{% static 'js/charts.js' %}",
    "{% static 'js/pwa.js' %}",
    "{% static 'icons/app-icon.svg' %}",
    "{% static 'icons/app-icon-192.svg' %}",
    "{% static 'icons/app-icon-512.svg' %}"
];

self.addEventListener("install", (event) => {
    event.waitUntil(
        caches.open(STATIC_CACHE).then((cache) => cache.addAll(APP_SHELL))
    );
    self.skipWaiting();
});

self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(
                keys
                    .filter((key) => ![STATIC_CACHE, PAGE_CACHE].includes(key))
                    .map((key) => caches.delete(key))
            )
        )
    );
    self.clients.claim();
});

self.addEventListener("fetch", (event) => {
    if (event.request.method !== "GET") {
        return;
    }

    const requestUrl = new URL(event.request.url);
    if (requestUrl.origin !== self.location.origin) {
        return;
    }

    if (event.request.mode === "navigate") {
        event.respondWith(
            fetch(event.request)
                .then((response) => {
                    const responseClone = response.clone();
                    caches.open(PAGE_CACHE).then((cache) => cache.put(event.request, responseClone));
                    return response;
                })
                .catch(async () => {
                    const cachedPage = await caches.match(event.request);
                    return cachedPage || caches.match("{% url 'offline' %}");
                })
        );
        return;
    }

    const isAppCodeAsset =
        requestUrl.pathname.startsWith("{% static 'css/' %}") ||
        requestUrl.pathname.startsWith("{% static 'js/' %}");

    if (isAppCodeAsset) {
        event.respondWith(
            fetch(event.request)
                .then((response) => {
                    const responseClone = response.clone();
                    caches.open(STATIC_CACHE).then((cache) => cache.put(event.request, responseClone));
                    return response;
                })
                .catch(async () => {
                    const cachedResponse = await caches.match(event.request);
                    return cachedResponse || Response.error();
                })
        );
        return;
    }

    event.respondWith(
        caches.match(event.request).then((cachedResponse) => {
            if (cachedResponse) {
                return cachedResponse;
            }

            return fetch(event.request).then((response) => {
                const responseClone = response.clone();
                caches.open(STATIC_CACHE).then((cache) => cache.put(event.request, responseClone));
                return response;
            });
        })
    );
});
