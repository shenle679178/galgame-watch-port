package com.dsh.galgame

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

data class SaveSlot(
    val index: Int,
    val time: Long = 0L,
    val nodeId: String = "",
    val nodeTitle: String = "",
    val lineIndex: Int = 0,
    val thumbnail: String? = null,
) {
    val exists: Boolean get() = time > 0L
}

class SaveStore(context: Context) {
    private val prefs = context.getSharedPreferences("galgame_saves", Context.MODE_PRIVATE)

    fun loadAll(count: Int): List<SaveSlot> {
        val raw = prefs.getString(KEY_SLOTS, null)
        val arr = if (raw.isNullOrBlank()) JSONArray() else JSONArray(raw)
        val map = HashMap<Int, SaveSlot>()
        for (i in 0 until arr.length()) {
            val o = arr.optJSONObject(i) ?: continue
            val idx = o.optInt("index", i)
            map[idx] = SaveSlot(
                index = idx,
                time = o.optLong("time", 0L),
                nodeId = o.optString("nodeId", ""),
                nodeTitle = o.optString("nodeTitle", ""),
                lineIndex = o.optInt("lineIndex", 0),
                thumbnail = o.optString("thumbnail", "").ifBlank { null },
            )
        }
        return (0 until count).map { map[it] ?: SaveSlot(it) }
    }

    fun save(slot: SaveSlot) {
        val all = loadAll(maxOf(slot.index + 1, 32)).toMutableList()
        while (all.size <= slot.index) all += SaveSlot(all.size)
        all[slot.index] = slot
        writeSlots(all)
    }

    fun readNodes(): Set<String> {
        val raw = prefs.getString(KEY_READ, null) ?: return emptySet()
        return try {
            val arr = JSONArray(raw)
            (0 until arr.length()).map { arr.optString(it) }.filter { it.isNotBlank() }.toSet()
        } catch (_: Exception) {
            emptySet()
        }
    }

    fun markRead(nodeId: String) {
        if (nodeId.isBlank()) return
        val set = readNodes().toMutableSet()
        if (set.add(nodeId)) {
            val arr = JSONArray()
            set.forEach { arr.put(it) }
            prefs.edit().putString(KEY_READ, arr.toString()).apply()
        }
    }

    fun isPageRead(key: String): Boolean {
        val raw = prefs.getString(KEY_READ_PAGES, null) ?: return false
        return runCatching {
            val arr = JSONArray(raw)
            (0 until arr.length()).any { arr.optString(it) == key }
        }.getOrDefault(false)
    }

    fun markPageRead(key: String) {
        if (key.isBlank() || isPageRead(key)) return
        val arr = runCatching {
            JSONArray(prefs.getString(KEY_READ_PAGES, "[]") ?: "[]")
        }.getOrDefault(JSONArray())
        arr.put(key)
        prefs.edit().putString(KEY_READ_PAGES, arr.toString()).apply()
    }

    fun latestSlot(): SaveSlot? =
        loadAll(32).filter { it.exists }.maxByOrNull { it.time }

    private fun writeSlots(all: List<SaveSlot>) {
        val arr = JSONArray()
        all.forEachIndexed { i, s ->
            if (!s.exists) return@forEachIndexed
            arr.put(JSONObject().apply {
                put("index", i)
                put("time", s.time)
                put("nodeId", s.nodeId)
                put("nodeTitle", s.nodeTitle)
                put("lineIndex", s.lineIndex)
                put("thumbnail", s.thumbnail ?: "")
            })
        }
        prefs.edit().putString(KEY_SLOTS, arr.toString()).apply()
    }

    companion object {
        private const val KEY_SLOTS = "slots"
        private const val KEY_READ = "read_nodes"
        private const val KEY_READ_PAGES = "read_pages"
        fun formatTime(ms: Long): String {
            if (ms <= 0L) return "空槽位"
            return SimpleDateFormat("MM-dd HH:mm", Locale.CHINA).format(Date(ms))
        }
    }
}
