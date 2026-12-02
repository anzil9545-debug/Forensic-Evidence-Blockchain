package com.forensic.evidence;

import android.app.Activity;
import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.util.Locale;

public class MainActivity extends Activity {
    private static final String SERVER_KEY = "server_url";
    private static final int LOCATION_PERMISSION_REQUEST = 41;
    private static final int NAVY = Color.rgb(7, 17, 31);
    private static final int PANEL = Color.rgb(23, 36, 58);
    private static final int BLUE = Color.rgb(2, 132, 199);

    private LinearLayout root;
    private WebView webView;
    private String serverUrl;
    private LocationManager locationManager;
    private LocationListener locationListener;
    private final Handler locationHandler = new Handler(Looper.getMainLooper());
    private final Runnable locationTimeout = () ->
            finishLocationRequest(null);

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(NAVY);
        getWindow().setNavigationBarColor(NAVY);

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(NAVY);
        setContentView(root);

        serverUrl = getPreferences(MODE_PRIVATE).getString(SERVER_KEY, "");
        if (serverUrl.isEmpty()) {
            showConnectionForm("");
        } else {
            showApplication();
        }
    }

    private void showConnectionForm(String initialUrl) {
        if (webView != null) {
            webView.stopLoading();
            webView.destroy();
            webView = null;
        }
        root.removeAllViews();
        root.setGravity(Gravity.CENTER);
        root.setPadding(dp(24), dp(24), dp(24), dp(24));

        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(22), dp(24), dp(22), dp(24));
        panel.setBackgroundColor(PANEL);
        root.addView(panel, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        TextView title = new TextView(this);
        title.setText(R.string.app_name);
        title.setTextColor(Color.rgb(56, 189, 248));
        title.setTextSize(24);
        title.setGravity(Gravity.CENTER);
        panel.addView(title);

        TextView instructions = new TextView(this);
        instructions.setText(R.string.server_help);
        instructions.setTextColor(Color.LTGRAY);
        instructions.setTextSize(15);
        instructions.setPadding(0, dp(18), 0, dp(12));
        panel.addView(instructions);

        EditText address = new EditText(this);
        address.setSingleLine(true);
        address.setInputType(
                android.text.InputType.TYPE_CLASS_TEXT
                        | android.text.InputType.TYPE_TEXT_VARIATION_URI);
        address.setHint(R.string.server_hint);
        address.setText(initialUrl);
        panel.addView(address);

        Button connect = new Button(this);
        connect.setText(R.string.connect);
        connect.setTextColor(Color.WHITE);
        connect.setBackgroundTintList(android.content.res.ColorStateList.valueOf(BLUE));
        connect.setOnClickListener(view -> connect(address.getText().toString()));
        panel.addView(connect);
    }

    private void connect(String enteredAddress) {
        String candidate = enteredAddress.trim();
        if (!candidate.startsWith("http://") && !candidate.startsWith("https://")) {
            candidate = "http://" + candidate;
        }
        Uri parsed = Uri.parse(candidate);
        String host = parsed.getHost();
        if ((!"http".equals(parsed.getScheme()) && !"https".equals(parsed.getScheme()))
                || host == null
                || "localhost".equalsIgnoreCase(host)
                || "127.0.0.1".equals(host)
                || parsed.getUserInfo() != null
                || parsed.getPort() == 0
                || parsed.getPort() > 65535
                || (parsed.getPath() != null
                    && !parsed.getPath().isEmpty()
                    && !"/".equals(parsed.getPath()))
                || parsed.getQuery() != null
                || parsed.getFragment() != null) {
            Toast.makeText(this, "Enter the PC server address only, such as http://192.168.1.25:8000", Toast.LENGTH_LONG).show();
            return;
        }

        serverUrl = candidate.replaceAll("/+$", "");
        getPreferences(MODE_PRIVATE).edit().putString(SERVER_KEY, serverUrl).apply();
        showApplication();
    }

    private void showApplication() {
        root.removeAllViews();
        root.setGravity(Gravity.NO_GRAVITY);
        root.setPadding(0, 0, 0, 0);

        LinearLayout toolbar = new LinearLayout(this);
        toolbar.setGravity(Gravity.CENTER_VERTICAL);
        toolbar.setPadding(dp(12), dp(4), dp(8), dp(4));
        toolbar.setBackgroundColor(PANEL);

        TextView title = new TextView(this);
        title.setText(R.string.app_name);
        title.setTextColor(Color.WHITE);
        title.setTextSize(16);
        toolbar.addView(title, new LinearLayout.LayoutParams(0, dp(48), 1));

        Button changeServer = new Button(this);
        changeServer.setText(R.string.change_server);
        changeServer.setTextSize(12);
        changeServer.setOnClickListener(view -> showConnectionForm(serverUrl));
        toolbar.addView(changeServer);
        root.addView(toolbar);

        webView = new WebView(this);
        webView.getSettings().setJavaScriptEnabled(true);
        webView.getSettings().setDomStorageEnabled(true);
        webView.addJavascriptInterface(new RegistrationBridge(), "ForensicLocation");
        webView.setWebChromeClient(new WebChromeClient());
        CookieManager.getInstance().setAcceptCookie(true);
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri target = request.getUrl();
                Uri base = Uri.parse(serverUrl);
                if (isConfiguredServer(target)) {
                    return false;
                }
                if (isMapsUrl(target)) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, target));
                    } catch (ActivityNotFoundException exception) {
                        Toast.makeText(MainActivity.this, "No app is available to open Maps.", Toast.LENGTH_SHORT).show();
                    }
                    return true;
                }
                Toast.makeText(MainActivity.this, "This app only opens pages from its configured server.", Toast.LENGTH_SHORT).show();
                return true;
            }
        });
        root.addView(webView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        webView.loadUrl(serverUrl + getString(R.string.start_path));
    }

    private boolean isConfiguredServer(Uri target) {
        Uri base = Uri.parse(serverUrl);
        return base.getHost() != null
                && base.getHost().equalsIgnoreCase(target.getHost())
                && base.getScheme().equals(target.getScheme())
                && base.getPort() == target.getPort();
    }

    private boolean isMapsUrl(Uri target) {
        String host = target.getHost();
        return "https".equals(target.getScheme())
                && (("www.google.com".equalsIgnoreCase(host)
                        && target.getPath() != null
                        && target.getPath().startsWith("/maps/"))
                    || "maps.google.com".equalsIgnoreCase(host));
    }

    private void requestCurrentLocation() {
        if (webView == null || webView.getUrl() == null
                || !isConfiguredServer(Uri.parse(webView.getUrl()))
                || Uri.parse(webView.getUrl()).getPath() == null
                || !Uri.parse(webView.getUrl()).getPath().startsWith("/register/")) {
            reportLocationError("Current location is only available on the registration form.");
            return;
        }

        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED
                && checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                    new String[]{
                            Manifest.permission.ACCESS_FINE_LOCATION,
                            Manifest.permission.ACCESS_COARSE_LOCATION,
                    },
                    LOCATION_PERMISSION_REQUEST);
            return;
        }
        startLocationRequest();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != LOCATION_PERMISSION_REQUEST) {
            return;
        }
        for (int result : grantResults) {
            if (result == PackageManager.PERMISSION_GRANTED) {
                startLocationRequest();
                return;
            }
        }
        reportLocationError("Location permission was denied. Allow it in Android app settings, or enter coordinates from Maps.");
    }

    private void startLocationRequest() {
        if (locationListener != null) {
            return;
        }
        locationManager = (LocationManager) getSystemService(LOCATION_SERVICE);
        if (locationManager == null) {
            reportLocationError("Location services are unavailable on this device.");
            return;
        }

        locationListener = new LocationListener() {
            @Override
            public void onLocationChanged(Location location) {
                finishLocationRequest(location);
            }

            @Override
            public void onProviderEnabled(String provider) {}

            @Override
            public void onProviderDisabled(String provider) {}

            @Override
            public void onStatusChanged(String provider, int status, Bundle extras) {}
        };

        boolean requested = false;
        boolean hasFineLocation = checkSelfPermission(
                Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        String[] providers = hasFineLocation
                ? new String[]{LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}
                : new String[]{LocationManager.NETWORK_PROVIDER};
        try {
            for (String provider : providers) {
                if (locationManager.isProviderEnabled(provider)) {
                    locationManager.requestLocationUpdates(
                            provider, 0, 0, locationListener, Looper.getMainLooper());
                    requested = true;
                }
            }
        } catch (SecurityException exception) {
            finishLocationRequest(null);
            reportLocationError("Android did not grant location access. Check the app's location permission.");
            return;
        }

        if (!requested) {
            reportLocationError("Turn on device location services and try again.");
            return;
        }
        locationHandler.removeCallbacks(locationTimeout);
        locationHandler.postDelayed(locationTimeout, 25000);
    }

    private void finishLocationRequest(Location location) {
        locationHandler.removeCallbacks(locationTimeout);
        if (locationListener != null && locationManager != null) {
            try {
                locationManager.removeUpdates(locationListener);
            } catch (SecurityException exception) {
                location = null;
            }
        }
        locationListener = null;

        if (location == null) {
            reportLocationError("Could not get your location. Check device location settings or enter coordinates from Maps.");
            return;
        }
        String callback = String.format(
                Locale.US,
                "window.forensicSetLocation(%.8f,%.8f)",
                location.getLatitude(),
                location.getLongitude());
        if (webView != null) {
            webView.evaluateJavascript(callback, null);
        }
    }

    private void reportLocationError(String message) {
        if (webView != null) {
            webView.evaluateJavascript(
                    "window.forensicLocationError(" + JSONObject.quote(message) + ")",
                    null);
        }
    }

    private final class RegistrationBridge {
        @JavascriptInterface
        public void requestCurrentLocation() {
            runOnUiThread(MainActivity.this::requestCurrentLocation);
        }

        @JavascriptInterface
        public void openMaps(String address) {
            runOnUiThread(() -> {
                Uri target = Uri.parse(address);
                if (!isMapsUrl(target)) {
                    Toast.makeText(MainActivity.this, "Only Google Maps links can be opened.", Toast.LENGTH_SHORT).show();
                    return;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, target));
                } catch (ActivityNotFoundException exception) {
                    Toast.makeText(MainActivity.this, "No app is available to open Maps.", Toast.LENGTH_SHORT).show();
                }
            });
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
