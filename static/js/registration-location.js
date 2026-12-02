(() => {
    const button = document.getElementById('use-current-location');
    const status = document.getElementById('location-status');
    const latitude = document.getElementById('latitude');
    const longitude = document.getElementById('longitude');
    const mapLink = document.getElementById('location-map');

    if (!button || !status || !latitude || !longitude || !mapLink) {
        return;
    }

    const showLocation = (lat, lng, error) => {
        button.disabled = false;
        if (error || !Number.isFinite(lat) || !Number.isFinite(lng)) {
            status.textContent = error || 'Could not read your current location. Enter the address manually.';
            return;
        }

        latitude.value = lat.toFixed(6);
        longitude.value = lng.toFixed(6);
        status.textContent = `Location added: ${latitude.value}, ${longitude.value}`;
        mapLink.href = `https://maps.google.com/?q=${latitude.value},${longitude.value}`;
        mapLink.hidden = false;
    };

    window.onNativeLocationResult = showLocation;

    button.addEventListener('click', () => {
        button.disabled = true;
        status.textContent = 'Requesting location permission...';
        if (window.AndroidLocation) {
            window.AndroidLocation.requestCurrentLocation();
            return;
        }

        if (!navigator.geolocation) {
            showLocation(NaN, NaN, 'Location access is unavailable in this browser. Open Maps, then enter its coordinates manually.');
            return;
        }

        navigator.geolocation.getCurrentPosition(
            ({ coords }) => showLocation(coords.latitude, coords.longitude),
            () => showLocation(NaN, NaN, 'Location could not be accessed. Allow location permission or open Maps and enter its coordinates manually.'),
            { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 },
        );
    });
})();
