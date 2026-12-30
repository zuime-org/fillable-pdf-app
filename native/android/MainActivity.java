package com.zuime.fillablepdf;

import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.util.Base64;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;

// Handles PDFs handed to the app via "Open with..." / the Android share sheet
// (e.g. a PDF received in WeChat). Reads the content:// or file:// URI and
// injects the bytes into the WebView so www/index.html can load them.
public class MainActivity extends BridgeActivity {
    private String pendingName;
    private String pendingBase64;
    private int retries = 0;
    private final Handler main = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        handleIncomingIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIncomingIntent(intent);
    }

    private void handleIncomingIntent(Intent intent) {
        if (intent == null) return;
        Uri uri = intent.getData();
        if (uri == null) {
            Object extra = intent.getParcelableExtra(Intent.EXTRA_STREAM);
            if (extra instanceof Uri) uri = (Uri) extra;
        }
        if (uri == null) return;
        try {
            InputStream is = getContentResolver().openInputStream(uri);
            if (is == null) return;
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = is.read(buf)) != -1) out.write(buf, 0, n);
            is.close();
            pendingBase64 = Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP);
            pendingName = queryName(uri);
            retries = 0;
            main.post(this::flush);
        } catch (Exception e) {
            android.util.Log.e("FillablePDF", "Failed to read incoming PDF", e);
        }
    }

    private String queryName(Uri uri) {
        String name = null;
        if ("content".equals(uri.getScheme())) {
            Cursor c = getContentResolver().query(uri, null, null, null, null);
            if (c != null) {
                try {
                    int idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                    if (idx >= 0 && c.moveToFirst()) name = c.getString(idx);
                } finally {
                    c.close();
                }
            }
        }
        if (name == null) name = uri.getLastPathSegment();
        return (name == null || !name.toLowerCase().endsWith(".pdf")) ? "document.pdf" : name;
    }

    private String jsQuote(String s) {
        return s.replace("\\", "\\\\")
                .replace("'", "\\'")
                .replace("\n", "\\n")
                .replace("\r", "\\r");
    }

    private void flush() {
        if (pendingBase64 == null) return;
        if (getBridge() == null || getBridge().getWebView() == null) {
            schedule();
            return;
        }
        String js = "window.__fillablePdfOpenExternal && window.__fillablePdfOpenExternal('"
                + jsQuote(pendingName) + "', '" + pendingBase64 + "')";
        getBridge().getWebView().evaluateJavascript(js, value -> {
            if ("true".equals(value)) {
                pendingBase64 = null;
                pendingName = null;
                retries = 0;
            } else {
                schedule();
            }
        });
    }

    private void schedule() {
        if (retries >= 40) { pendingBase64 = null; pendingName = null; return; }
        retries++;
        main.postDelayed(this::flush, 250);
    }
}
