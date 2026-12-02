package com.forensic.evidence;

import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.app.Activity;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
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

public class MainActivity extends Activity {
    private static final String SERVER_KEY = "server_url";
    private static final int LOCATION_PERMISSION_REQUEST = 4201;
    private static final int NAVY = Color.rgb(7, 17, 31);
    private static final int PANEL = Color.rgb(23, 36, 58);
    private static final int BLUE = Color.rgb(2, 132, 199);

    private LinearLayout root;
    private WebView webView;
    private String serverUrl;
    private boolean locationRequestActive;
    private LocationListener pendingLocationListener;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final Runnable locationTimeout = () ->
            finishLocationRequest(null, "Location request timed out. Enter the address manually.");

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
        webView.addJavascriptInterface(new LocationBridge(), "AndroidLocation");
        webView.setWebChromeClient(new WebChromeClient());
        CookieManager.getInstance().setAcceptCookie(true);
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri target = request.getUrl();
                if (isMapsUrl(target)) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, target));
                    } catch (ActivityNotFoundException exception) {
                        Toast.makeText(MainActivity.this, "No Maps app is available on this device.", Toast.LENGTH_LONG).show();
                    }
                    return true;
                }
                Uri base = Uri.parse(serverUrl);
                if (base.getHost() != null
                        && base.getHost().equalsIgnoreCase(target.getHost())
                        && base.getScheme().equals(target.getScheme())
                        && base.getPort() == target.getPort()) {
                    return false;
                }
                Toast.makeText(MainActivity.this, "This app only opens pages from its configured server.", Toast.LENGTH_SHORT).show();
                return true;
            }
        });
        root.addView(webView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        webView.loadUrl(serverUrl + getString(R.string.start_path));
    }

    private boolean isMapsUrl(Uri uri) {
        String host = uri.getHost();
        return "geo".equals(uri.getScheme())
                || "maps.google.com".equalsIgnoreCase(host)
                || ("www.google.com".equalsIgnoreCase(host)
                    && uri.getPath() != null
                    && uri.getPath().startsWith("/maps"));
    }

    private final class LocationBridge {
        @JavascriptInterface
        public void requestCurrentLocation() {
            runOnUiThread(() -> {
                if (!isRegistrationPage()) {
                    sendLocationResult(null, "Location can only be requested on a registration form.");
                    return;
                }
                beginLocationRequest();
            });
        }
    }

    private boolean isRegistrationPage() {
        if (webView == null || webView.getUrl() == null) {
            return false;
        }
        Uri page = Uri.parse(webView.getUrl());
        Uri base = Uri.parse(serverUrl);
        String path = page.getPath();
        return base.getHost() != null
                && base.getHost().equalsIgnoreCase(page.getHost())
                && base.getScheme().equals(page.getScheme())
                && base.getPort() == page.getPort()
                && ("/register/court/".equals(path)
                    || "/register/police/".equals(path)
                    || "/register/staff/".equals(path));
    }

    private void beginLocationRequest() {
        if (hasLocationPermission()) {
            requestCurrentLocation();
            return;
        }
        requestPermissions(
                new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION},
                LOCATION_PERMISSION_REQUEST
        );
    }

    private boolean hasLocationPermission() {
        return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)
                    == PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)
                    == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode,
            String[] permissions,
            int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != LOCATION_PERMISSION_REQUEST) {
            return;
        }
        if (hasLocationPermission()) {
            requestCurrentLocation();
        } else {
            sendLocationResult(null, "Location permission was denied. Enter the address manually.");
        }
    }

    private void requestCurrentLocation() {
        LocationManager manager = (LocationManager) getSystemService(LOCATION_SERVICE);
        if (manager == null) {
            sendLocationResult(null, "Device location services are unavailable. Enter the address manually.");
            return;
        }
        boolean finePermission = checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)
                == PackageManager.PERMISSION_GRANTED;
        String provider = finePermission && manager.isProviderEnabled(LocationManager.GPS_PROVIDER)
                ? LocationManager.GPS_PROVIDER
                : manager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)
                    ? LocationManager.NETWORK_PROVIDER
                    : null;
        if (provider == null) {
            sendLocationResult(null, "Turn on device location services or enter the address manually.");
            return;
        }

        locationRequestActive = true;
        mainHandler.postDelayed(locationTimeout, 20000);
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                manager.getCurrentLocation(provider, null, getMainExecutor(), location ->
                        finishLocationRequest(
                                location,
                                location == null
                                        ? "Could not read your current location. Enter the address manually."
                                        : null
                        ));
            } else {
                pendingLocationListener = location ->
                        finishLocationRequest(location, null);
                manager.requestSingleUpdate(
                        provider,
                        pendingLocationListener,
                        Looper.getMainLooper()
                );
            }
        } catch (SecurityException exception) {
            finishLocationRequest(null, "Location permission is required to read your current location.");
        }
    }

    private void finishLocationRequest(Location location, String error) {
        if (!locationRequestActive) {
            return;
        }
        locationRequestActive = false;
        mainHandler.removeCallbacks(locationTimeout);
        if (pendingLocationListener != null) {
            LocationManager manager = (LocationManager) getSystemService(LOCATION_SERVICE);
            manager.removeUpdates(pendingLocationListener);
            pendingLocationListener = null;
        }
        sendLocationResult(location, error);
    }

    private void sendLocationResult(Location location, String error) {
        if (webView == null) {
            return;
        }
        String script = location == null
                ? "window.onNativeLocationResult && window.onNativeLocationResult(NaN, NaN, "
                    + JSONObject.quote(error) + ");"
                : "window.onNativeLocationResult && window.onNativeLocationResult("
                    + location.getLatitude() + ", " + location.getLongitude() + ", null);";
        webView.post(() -> webView.evaluateJavascript(script, null));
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
