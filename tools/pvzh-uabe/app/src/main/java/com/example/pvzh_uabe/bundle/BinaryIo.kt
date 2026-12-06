// SPDX-License-Identifier: GPL-3.0-or-later
// Archived from the July 2026 PVZHUABE Android prototype.

package com.example.pvzh_uabe.bundle

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.charset.StandardCharsets

internal fun align(n: Int, a: Int): Int = (n + (a - 1)) and (a - 1).inv()

internal class ByteReader(private val data: ByteArray, var position: Int = 0) {
    fun remaining(): Int = data.size - position

    fun readBytes(count: Int): ByteArray {
        require(position + count <= data.size) { "EOF reading $count at $position / ${data.size}" }
        val out = data.copyOfRange(position, position + count)
        position += count
        return out
    }

    fun readUInt32BE(): Long {
        val b = readBytes(4)
        return ((b[0].toLong() and 0xff) shl 24) or
            ((b[1].toLong() and 0xff) shl 16) or
            ((b[2].toLong() and 0xff) shl 8) or
            (b[3].toLong() and 0xff)
    }

    fun readInt32BE(): Int = readUInt32BE().toInt()

    fun readInt64BE(): Long {
        val hi = readUInt32BE()
        val lo = readUInt32BE()
        return (hi shl 32) or lo
    }

    fun readUInt16BE(): Int {
        val b = readBytes(2)
        return ((b[0].toInt() and 0xff) shl 8) or (b[1].toInt() and 0xff)
    }

    fun readCString(): String {
        val start = position
        while (position < data.size && data[position] != 0.toByte()) position++
        require(position < data.size) { "Unterminated cstring at $start" }
        val s = String(data, start, position - start, StandardCharsets.UTF_8)
        position++ // skip null
        return s
    }

    fun alignTo(a: Int) {
        position = align(position, a)
    }
}

internal class ByteWriter {
    private val buf = ArrayList<Byte>(64 * 1024)

    val size: Int get() = buf.size

    fun toByteArray(): ByteArray = ByteArray(buf.size) { buf[it] }

    fun writeByte(b: Int) {
        buf.add(b.toByte())
    }

    fun writeBytes(bytes: ByteArray) {
        for (b in bytes) buf.add(b)
    }

    fun writeUInt32BE(v: Long) {
        writeByte(((v ushr 24) and 0xff).toInt())
        writeByte(((v ushr 16) and 0xff).toInt())
        writeByte(((v ushr 8) and 0xff).toInt())
        writeByte((v and 0xff).toInt())
    }

    fun writeInt32BE(v: Int) = writeUInt32BE(v.toLong() and 0xffffffffL)

    fun writeInt64BE(v: Long) {
        writeUInt32BE((v ushr 32) and 0xffffffffL)
        writeUInt32BE(v and 0xffffffffL)
    }

    fun writeUInt16BE(v: Int) {
        writeByte((v ushr 8) and 0xff)
        writeByte(v and 0xff)
    }

    fun writeCString(s: String) {
        writeBytes(s.toByteArray(StandardCharsets.UTF_8))
        writeByte(0)
    }

    fun alignTo(a: Int) {
        val pad = align(buf.size, a) - buf.size
        repeat(pad) { writeByte(0) }
    }

    fun setInt64BE(offset: Int, v: Long) {
        buf[offset] = ((v ushr 56) and 0xff).toByte()
        buf[offset + 1] = ((v ushr 48) and 0xff).toByte()
        buf[offset + 2] = ((v ushr 40) and 0xff).toByte()
        buf[offset + 3] = ((v ushr 32) and 0xff).toByte()
        buf[offset + 4] = ((v ushr 24) and 0xff).toByte()
        buf[offset + 5] = ((v ushr 16) and 0xff).toByte()
        buf[offset + 6] = ((v ushr 8) and 0xff).toByte()
        buf[offset + 7] = (v and 0xff).toByte()
    }
}

internal fun writeAlignedString(s: ByteArray): ByteArray {
    val len = 4 + s.size
    val padded = align(len, 4)
    val out = ByteArray(padded)
    ByteBuffer.wrap(out).order(ByteOrder.LITTLE_ENDIAN).putInt(s.size)
    System.arraycopy(s, 0, out, 4, s.size)
    return out
}

internal fun readAlignedString(buf: ByteArray, offset: Int): Pair<ByteArray, Int> {
    val length = ByteBuffer.wrap(buf, offset, 4).order(ByteOrder.LITTLE_ENDIAN).int
    val start = offset + 4
    val raw = buf.copyOfRange(start, start + length)
    val next = align(start + length, 4)
    return raw to next
}

internal fun indexOf(haystack: ByteArray, needle: ByteArray, from: Int = 0): Int {
    outer@ for (i in from..haystack.size - needle.size) {
        for (j in needle.indices) {
            if (haystack[i + j] != needle[j]) continue@outer
        }
        return i
    }
    return -1
}

internal fun longToLeBytes(v: Long): ByteArray =
    ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putLong(v).array()

internal fun putLongLe(buf: ByteArray, offset: Int, v: Long) {
    ByteBuffer.wrap(buf, offset, 8).order(ByteOrder.LITTLE_ENDIAN).putLong(v)
}

internal fun putIntLe(buf: ByteArray, offset: Int, v: Int) {
    ByteBuffer.wrap(buf, offset, 4).order(ByteOrder.LITTLE_ENDIAN).putInt(v)
}

internal fun getLongLe(buf: ByteArray, offset: Int): Long =
    ByteBuffer.wrap(buf, offset, 8).order(ByteOrder.LITTLE_ENDIAN).long

internal fun getIntLe(buf: ByteArray, offset: Int): Int =
    ByteBuffer.wrap(buf, offset, 4).order(ByteOrder.LITTLE_ENDIAN).int
