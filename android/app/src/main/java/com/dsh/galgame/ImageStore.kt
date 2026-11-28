package com.dsh.galgame

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap

class ImageStore(private val context: Context) {
    private val cache = LinkedHashMap<String, ImageBitmap?>()

    fun load(path: String?): ImageBitmap? {
        if (path.isNullOrBlank()) return null
        synchronized(cache) {
            if (cache.containsKey(path)) return cache[path]
            val bmp = try {
                context.assets.open("resource-pack/$path").use { input ->
                    BitmapFactory.decodeStream(input)?.asImageBitmap()
                }
            } catch (_: Exception) {
                null
            }
            cache[path] = bmp
            return bmp
        }
    }
}
