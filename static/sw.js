const CACHE_NAME = 'crediq-v2.0.0';
const urlsToCache = [
  '/static/animated_scorecard.html',
  '/static/credit_simulator.html',
  '/static/manifest.json',
  '/static/style.css',
  '/static/app.js',
  '/static/crediq_app.html',
  'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css'
];

self.addEventListener('install', function(event) {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(function(cache) {
        console.log('Opened cache');
        return cache.addAll(urlsToCache);
      })
  );
});

self.addEventListener('fetch', function(event) {
  event.respondWith(
    caches.match(event.request)
      .then(function(response) {
        // Cache hit - return response
        if (response) {
          return response;
        }
        return fetch(event.request);
      }
    )
  );
});

self.addEventListener('activate', function(event) {
  event.waitUntil(
    caches.keys().then(function(cacheNames) {
      return Promise.all(
        cacheNames.map(function(cacheName) {
          // Delete all old caches to force refresh
          return caches.delete(cacheName);
        })
      );
    }).then(function() {
      // Force immediate activation
      return self.clients.claim();
    })
  );
});

// Handle background sync for offline score calculations
self.addEventListener('sync', function(event) {
  if (event.tag === 'background-sync') {
    event.waitUntil(doBackgroundSync());
  }
});

function doBackgroundSync() {
  return new Promise((resolve, reject) => {
    // Store offline calculations for when connection is restored
    console.log('Background sync triggered');
    resolve();
  });
}

// Push notification support
self.addEventListener('push', function(event) {
  const options = {
    body: event.data ? event.data.text() : 'Your credit score has been updated!',
    icon: '/static/manifest.json',
    badge: '/static/manifest.json',
    vibrate: [200, 100, 200],
    data: {
      dateOfArrival: Date.now(),
      primaryKey: 1
    },
    actions: [
      {
        action: 'explore',
        title: 'View Score',
        icon: '/static/manifest.json'
      },
      {
        action: 'close',
        title: 'Close',
        icon: '/static/manifest.json'
      }
    ]
  };

  event.waitUntil(
    self.registration.showNotification('CrediQ Update', options)
  );
});

self.addEventListener('notificationclick', function(event) {
  event.notification.close();

  if (event.action === 'explore') {
    event.waitUntil(
      clients.openWindow('/static/animated_scorecard.html')
    );
  }
});