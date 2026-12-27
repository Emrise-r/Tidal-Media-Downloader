package io.github.emrise_r.tidaldl.login;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.PersistableBundle;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.URL;

/**
 * Receives TIDAL's login redirect (tidal://login/auth?code=..&state=..) and hands it to
 * the tidal-dl process waiting in Termux, over the loopback server that pkce.py opens.
 *
 * tidal-dl checks `state` and holds the PKCE verifier, so this app never decides whether a
 * login is genuine. The code is a credential: never log it or show it on screen.
 */
public class CallbackActivity extends Activity {
    /** pkce.DEFAULT_PORT in tidal-dl. */
    private static final String CALLBACK = "http://127.0.0.1:8989/callback";
    private static final String TERMUX = "com.termux";

    private TextView message;
    private Button copy;
    private Button termux;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        buildUi();

        Uri link = Intent.ACTION_VIEW.equals(getIntent().getAction()) ? getIntent().getData() : null;
        // Another app can start us explicitly with any link, so check it despite the filter.
        if (link == null || !"tidal".equals(link.getScheme()) || !"login".equals(link.getHost())
                || !"/auth".equals(link.getPath())) {
            show(R.string.ready, null);
            return;
        }
        String code = link.getQueryParameter("code");
        String state = link.getQueryParameter("state");
        if (code == null || code.isEmpty() || state == null) {
            show(R.string.tidal_error, null);
            return;
        }
        message.setText(R.string.sending);
        deliver(link, code, state);
    }

    private void deliver(final Uri link, String code, String state) {
        final String target = Uri.parse(CALLBACK).buildUpon()
                .appendQueryParameter("code", code)
                .appendQueryParameter("state", state)
                .build().toString();
        new Thread(new Runnable() {
            @Override
            public void run() {
                final int status = send(target);
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (!isFinishing()) onResult(status, link);
                    }
                });
            }
        }).start();
    }

    /** Returns the HTTP status, or -1 when nothing is listening. */
    private static int send(String target) {
        HttpURLConnection http = null;
        try {
            // NO_PROXY: a Wi-Fi proxy must never receive the login code.
            http = (HttpURLConnection) new URL(target).openConnection(Proxy.NO_PROXY);
            http.setConnectTimeout(3000);
            http.setReadTimeout(5000);
            http.setInstanceFollowRedirects(false);
            return http.getResponseCode();
        } catch (IOException e) {
            return -1;
        } finally {
            if (http != null) http.disconnect();
        }
    }

    private void onResult(int status, Uri link) {
        if (status == HttpURLConnection.HTTP_OK) {
            Toast.makeText(this, R.string.sent, Toast.LENGTH_SHORT).show();
            openTermux();
            finish();
        } else if (status == HttpURLConnection.HTTP_BAD_REQUEST) {
            show(R.string.rejected, null);
        } else {
            show(R.string.not_waiting, link);
        }
    }

    /** Shows a message; the copy button only appears when there is a link worth pasting. */
    private void show(int text, final Uri link) {
        message.setText(text);
        termux.setVisibility(View.VISIBLE);
        copy.setVisibility(link == null ? View.GONE : View.VISIBLE);
        copy.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                copyLink(link);
            }
        });
    }

    private void copyLink(Uri link) {
        ClipData clip = ClipData.newPlainText("tidal-dl login", link.toString());
        // ClipDescription.EXTRA_IS_SENSITIVE (API 33): hide it in the clipboard preview.
        PersistableBundle extras = new PersistableBundle();
        extras.putBoolean("android.content.extra.IS_SENSITIVE", true);
        clip.getDescription().setExtras(extras);
        ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(clip);
        Toast.makeText(this, R.string.copied, Toast.LENGTH_SHORT).show();
    }

    private void openTermux() {
        Intent intent = getPackageManager().getLaunchIntentForPackage(TERMUX);
        if (intent == null) {
            Toast.makeText(this, R.string.no_termux, Toast.LENGTH_LONG).show();
            return;
        }
        startActivity(intent);
    }

    private void buildUi() {
        int pad = Math.round(24 * getResources().getDisplayMetrics().density);

        message = new TextView(this);
        message.setTextSize(16);
        message.setPadding(0, 0, 0, pad / 2);

        copy = new Button(this);
        copy.setText(R.string.copy_link);
        copy.setVisibility(View.GONE);

        termux = new Button(this);
        termux.setText(R.string.open_termux);
        termux.setVisibility(View.GONE);
        termux.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                openTermux();
                finish();
            }
        });

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(pad, pad, pad, pad);
        box.addView(message);
        box.addView(copy);
        box.addView(termux);
        setContentView(box);
    }
}
