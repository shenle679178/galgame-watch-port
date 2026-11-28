package com.dsh.mapcn;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

/** 小圆盘指南针：红针指北，随方位角反向旋转 */
public class CompassView extends View {

    private final Paint ring = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint needleN = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint needleS = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint label = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();

    private float azimuth = 0f;

    public CompassView(Context c) {
        super(c);
        ring.setStyle(Paint.Style.STROKE);
        ring.setStrokeWidth(3f);
        ring.setColor(0x99FFFFFF);

        needleN.setStyle(Paint.Style.FILL);
        needleN.setColor(0xFFFF5252);

        needleS.setStyle(Paint.Style.FILL);
        needleS.setColor(0xCCFFFFFF);

        label.setColor(0xFFFFFFFF);
        label.setTextAlign(Paint.Align.CENTER);
        label.setFakeBoldText(true);
    }

    public void setAzimuth(float a) {
        azimuth = a;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas c) {
        int w = getWidth();
        int h = getHeight();
        float cx = w / 2f;
        float cy = h / 2f;
        float r = Math.min(w, h) / 2f - dp(3);

        c.drawCircle(cx, cy, r, ring);

        c.save();
        c.rotate(-azimuth, cx, cy);

        path.reset();
        path.moveTo(cx, cy - r * 0.82f);
        path.lineTo(cx - r * 0.26f, cy);
        path.lineTo(cx + r * 0.26f, cy);
        path.close();
        c.drawPath(path, needleN);

        path.reset();
        path.moveTo(cx, cy + r * 0.82f);
        path.lineTo(cx - r * 0.26f, cy);
        path.lineTo(cx + r * 0.26f, cy);
        path.close();
        c.drawPath(path, needleS);

        c.restore();

        label.setTextSize(r * 0.52f);
        c.drawText("N", cx, cy - r * 0.30f, label);
    }

    private float dp(float v) {
        return v * getResources().getDisplayMetrics().density;
    }
}