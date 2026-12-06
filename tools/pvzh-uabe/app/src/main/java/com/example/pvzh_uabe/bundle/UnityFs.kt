// SPDX-License-Identifier: GPL-3.0-or-later
// Archived from the July 2026 PVZHUABE Android prototype.

package com.example.pvzh_uabe.bundle

import net.jpountz.lz4.LZ4Factory

/**
 * Minimal UnityFS reader/writer for PVZH card_data bundles
 * (single CAB node, LZ4/LZ4HC blocks, Unity 2022.3 style flags).
 */
data class UnityFsMeta(
    val version: Int,
    val player: String,
    val engine: String,
    val flags: Int,
    val blocksHash: ByteArray,
    val nodePath: String,
    val nodeFlags: Int,
)

object UnityFs {
    private val lz4 = LZ4Factory.safeInstance()
    private val decompressor = lz4.safeDecompressor()
    private val compressor = lz4.fastCompressor()

    fun parse(data: ByteArray): Pair<UnityFsMeta, ByteArray> {
        val r = ByteReader(data)
        val sig = r.readCString()
        require(sig == "UnityFS") { "Not UnityFS: $sig" }
        val version = r.readInt32BE()
        val player = r.readCString()
        val engine = r.readCString()
        r.readInt64BE() // size
        val csize = r.readUInt32BE().toInt()
        val usize = r.readUInt32BE().toInt()
        val flags = r.readInt32BE()
        if (version >= 7) r.alignTo(16)
        require(csize in 1..r.remaining()) { "Invalid compressed block information size" }

        val blocksInfoComp: ByteArray
        var dataCursor: Int
        val dataEnd: Int
        if ((flags and 0x80) != 0) {
            dataEnd = data.size - csize
            blocksInfoComp = data.copyOfRange(dataEnd, data.size)
            dataCursor = r.position
        } else {
            blocksInfoComp = r.readBytes(csize)
            dataCursor = r.position
            dataEnd = data.size
        }

        val blocksInfo = decompress(blocksInfoComp, usize, flags and 0x3F)
        val bi = ByteReader(blocksInfo)
        val hash = bi.readBytes(16)
        val blockCount = bi.readInt32BE()
        require(blockCount in 0..(bi.remaining() / 10)) { "Invalid block count: $blockCount" }
        data class Block(val u: Int, val c: Int, val f: Int)
        val blocks = ArrayList<Block>(blockCount)
        repeat(blockCount) {
            val u = bi.readUInt32BE().toInt()
            val c = bi.readUInt32BE().toInt()
            val f = bi.readUInt16BE()
            require(u >= 0 && c >= 0) { "Block size exceeds integer range" }
            blocks.add(Block(u, c, f))
        }
        val nodeCount = bi.readInt32BE()
        require(nodeCount == 1) { "Expected 1 node, got $nodeCount" }
        val nodeOff = bi.readInt64BE()
        val nodeSize = bi.readInt64BE()
        val nodeFlags = bi.readInt32BE()
        val nodePath = bi.readCString()
        val streamSize = blocks.sumOf { it.u.toLong() }
        require(streamSize <= Int.MAX_VALUE && nodeOff in 0..streamSize && nodeSize in 0..(streamSize - nodeOff)) {
            "CAB node exceeds declared data size"
        }

        if ((flags and 0x200) != 0) {
            dataCursor = align(dataCursor, 16)
        }
        require(dataCursor in 0..dataEnd) { "Invalid block data offset" }

        val stream = ByteWriter()
        var pos = dataCursor
        for (b in blocks) {
            require(b.c <= dataEnd - pos) { "Truncated block data" }
            val chunk = data.copyOfRange(pos, pos + b.c)
            pos += b.c
            val unc = decompress(chunk, b.u, b.f and 0x3F)
            stream.writeBytes(unc)
        }
        val full = stream.toByteArray()
        val cab = full.copyOfRange(nodeOff.toInt(), (nodeOff + nodeSize).toInt())
        val meta = UnityFsMeta(version, player, engine, flags, hash, nodePath, nodeFlags)
        return meta to cab
    }

    fun build(meta: UnityFsMeta, cab: ByteArray, blockSize: Int = 0x20000): ByteArray {
        data class CompBlock(val compressed: ByteArray, val unc: Int, val flags: Int)
        val blocks = ArrayList<CompBlock>()
        var i = 0
        while (i < cab.size) {
            val end = minOf(i + blockSize, cab.size)
            val chunk = cab.copyOfRange(i, end)
            val maxLen = compressor.maxCompressedLength(chunk.size)
            val compBuf = ByteArray(maxLen)
            val compLen = compressor.compress(chunk, 0, chunk.size, compBuf, 0, maxLen)
            blocks.add(CompBlock(compBuf.copyOf(compLen), chunk.size, 0x02))
            i = end
        }

        val bi = ByteWriter()
        bi.writeBytes(meta.blocksHash)
        bi.writeInt32BE(blocks.size)
        for (b in blocks) {
            bi.writeUInt32BE(b.unc.toLong())
            bi.writeUInt32BE(b.compressed.size.toLong())
            bi.writeUInt16BE(b.flags)
        }
        bi.writeInt32BE(1)
        bi.writeInt64BE(0)
        bi.writeInt64BE(cab.size.toLong())
        bi.writeInt32BE(meta.nodeFlags)
        bi.writeCString(meta.nodePath)
        val biBytes = bi.toByteArray()
        val biMax = compressor.maxCompressedLength(biBytes.size)
        val biCompBuf = ByteArray(biMax)
        val biCompLen = compressor.compress(biBytes, 0, biBytes.size, biCompBuf, 0, biMax)
        val biComp = biCompBuf.copyOf(biCompLen)

        // BlockInfoNeedPaddingAtStart | Combined | LZ4
        val flags = 0x200 or 0x40 or 0x02

        val out = ByteWriter()
        out.writeCString("UnityFS")
        out.writeInt32BE(meta.version)
        out.writeCString(meta.player)
        out.writeCString(meta.engine)
        val sizePos = out.size
        out.writeInt64BE(0)
        out.writeUInt32BE(biComp.size.toLong())
        out.writeUInt32BE(biBytes.size.toLong())
        out.writeInt32BE(flags)
        out.alignTo(16)
        out.writeBytes(biComp)
        out.alignTo(16)
        for (b in blocks) out.writeBytes(b.compressed)
        val result = out.toByteArray()
        // patch total size
        val tmp = ByteWriter()
        // rewrite size field via direct put
        val mutable = result.copyOf()
        putLongBe(mutable, sizePos, mutable.size.toLong())
        return mutable
    }

    private fun decompress(data: ByteArray, uncompressedSize: Int, compression: Int): ByteArray {
        require(uncompressedSize >= 0) { "Uncompressed size exceeds integer range" }
        return when (compression) {
            0 -> {
                require(data.size == uncompressedSize) { "Uncompressed block size mismatch" }
                data
            }
            2, 3 -> {
                // Raw LZ4 match-length extension bytes add at most 255 output bytes each.
                require(uncompressedSize <= data.size.toLong() * 255) { "Invalid LZ4 expansion size" }
                val out = ByteArray(uncompressedSize)
                val decodedSize = decompressor.decompress(data, 0, data.size, out, 0, out.size)
                require(decodedSize == out.size) { "LZ4 block size mismatch" }
                out
            }
            else -> error("Unsupported compression $compression")
        }
    }

    private fun putLongBe(buf: ByteArray, offset: Int, v: Long) {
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
