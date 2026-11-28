package com.dsh.galgame

import android.content.Context

data class GameSettings(
    val fontSize: Int = 22,
    val textSpeed: Int = 30,
    val autoPlayDelay: Int = 1600,
    val screenAlwaysOn: Boolean = true,
    val screenBrightness: Int = 40,
    val dimLevel: Int = 15,
    val boldText: Boolean = false,
    val skipOnlyRead: Boolean = true,
    val unreadColor: String = "#ffffff",
    val readColor: String = "#d495d4",
)

class SettingsStore(context: Context) {
    private val prefs = context.getSharedPreferences("galgame_settings", Context.MODE_PRIVATE)

    fun load(): GameSettings = GameSettings(
        fontSize = prefs.getInt("fontSize", 22).coerceIn(16, 40),
        textSpeed = prefs.getInt("textSpeed", 30).coerceIn(5, 40),
        autoPlayDelay = prefs.getInt("autoPlayDelay", 1600).coerceIn(500, 3000),
        screenAlwaysOn = prefs.getBoolean("screenAlwaysOn", true),
        screenBrightness = prefs.getInt("screenBrightness", 40).coerceIn(10, 100),
        dimLevel = prefs.getInt("dimLevel", 15).coerceIn(0, 60),
        boldText = prefs.getBoolean("boldText", false),
        skipOnlyRead = prefs.getBoolean("skipOnlyRead", true),
        unreadColor = prefs.getString("unreadColor", "#ffffff") ?: "#ffffff",
        readColor = prefs.getString("readColor", "#d495d4") ?: "#d495d4",
    )

    fun save(s: GameSettings) {
        prefs.edit()
            .putInt("fontSize", s.fontSize)
            .putInt("textSpeed", s.textSpeed)
            .putInt("autoPlayDelay", s.autoPlayDelay)
            .putBoolean("screenAlwaysOn", s.screenAlwaysOn)
            .putInt("screenBrightness", s.screenBrightness)
            .putInt("dimLevel", s.dimLevel)
            .putBoolean("boldText", s.boldText)
            .putBoolean("skipOnlyRead", s.skipOnlyRead)
            .putString("unreadColor", s.unreadColor)
            .putString("readColor", s.readColor)
            .apply()
    }
}
