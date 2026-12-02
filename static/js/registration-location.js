(() => {
    const latitude = document.getElementById('latitude');
    const longitude = document.getElementById('longitude');
    const locationButton = document.querySelector('[data-current-location]');
    const locationStatus = document.querySelector('[data-location-status]');
    const mapsLink = document.querySelector('[data-maps-link]');

    if (!latitude || !longitude || !locationButton || !locationStatus || !mapsLink) {
        return;
    }

    const updateMapsLink = () => {
        const coordinates = [latitude.value.trim(), longitude.value.trim()];
        const query = coordinates.every(Boolean)
            ? coordinates.join(',')
            : ['building', 'department', 'area', 'street', 'village', 'landmark', 'city', 'pincode']
                .map((id) => document.getElementById(id)?.value.trim())
                .filter(Boolean)
                .join(', ');
        const url = new URL('https://www.google.com/maps/search/');
        url.searchParams.set('api', '1');
        if (query) {
            url.searchParams.set('query', query);
        }
        mapsLink.href = url.toString();
    };

    const setLocation = (lat, lon) => {
        latitude.value = Number(lat).toFixed(6);
        longitude.value = Number(lon).toFixed(6);
        locationStatus.textContent = 'Current coordinates added. Open Maps to check the pin.';
        updateMapsLink();
    };

    window.forensicSetLocation = setLocation;
    window.forensicLocationError = (message) => {
        locationStatus.textContent = message;
    };

    locationButton.addEventListener('click', () => {
        locationStatus.textContent = 'Getting your current location...';
        if (window.ForensicLocation) {
            window.ForensicLocation.requestCurrentLocation();
            return;
        }
        if (!navigator.geolocation) {
            locationStatus.textContent = 'Location is not supported by this browser. You can enter coordinates from Maps.';
            return;
        }

        navigator.geolocation.getCurrentPosition(
            ({ coords }) => setLocation(coords.latitude, coords.longitude),
            ({ code }) => {
                const messages = {
                    1: 'Location permission was denied. Allow location access in your browser settings, or enter coordinates from Maps.',
                    2: 'Your current location is unavailable. Check that location services are enabled, or enter coordinates from Maps.',
                    3: 'Finding your location timed out. Try again, or enter coordinates from Maps.',
                };
                locationStatus.textContent = messages[code]
                    || 'Could not get your location. You can enter coordinates from Maps.';
            },
            { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 },
        );
    });

    [latitude, longitude].forEach((input) => input.addEventListener('input', updateMapsLink));
    ['building', 'street', 'area', 'city', 'pincode'].forEach((id) => {
        document.getElementById(id)?.addEventListener('input', updateMapsLink);
    });

    mapsLink.addEventListener('click', (event) => {
        if (window.ForensicLocation) {
            event.preventDefault();
            window.ForensicLocation.openMaps(mapsLink.href);
        }
    });

    updateMapsLink();
})();