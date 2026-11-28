package com.dsh.galgame

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

/**
 * 分块读取剧本。script-index.json 只存节点元数据，正文按 chunk 懒加载，
 * 避免一次解析 8 MB / 55,901 页导致启动 ANR。
 */
class ScriptStore(
    private val context: Context,
    private val pack: ResourcePack,
) {
    private val cache = LinkedHashMap<String, List<StoryLine>>()
    private val lock = Any()

    suspend fun lines(nodeId: String): List<StoryLine> = withContext(Dispatchers.IO) {
        synchronized(lock) { cache[nodeId] }?.let { return@withContext it }
        val node = pack.nodes[nodeId]
        if (node != null && node.lines.isNotEmpty()) return@withContext node.lines
        val loaded = parse(nodeId)
        synchronized(lock) {
            if (cache.size > 5) cache.clear()
            cache[nodeId] = loaded
        }
        loaded
    }

    private fun parse(nodeId: String): List<StoryLine> {
        return runCatching {
            val text = context.assets
                .open("resource-pack/scripts/$nodeId.json")
                .bufferedReader(Charsets.UTF_8).use { it.readText() }
            val arr = JSONObject(text).optJSONArray("lines") ?: return emptyList()
            val out = ArrayList<StoryLine>(arr.length())
            for (i in 0 until arr.length()) {
                out += PackLoader.parseLine(arr.getJSONObject(i))
            }
            out
        }.getOrDefault(emptyList())
    }
}
