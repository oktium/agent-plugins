import { createHash } from 'node:crypto'
import { constants } from 'node:fs'
import { open } from 'node:fs/promises'

const maxBytes = 20 * 1024 * 1024
const pngSignature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])
const jpegSignature = Buffer.from([255, 216, 255])

function contentTypeOf (bytes) {
  if (bytes.subarray(0, 8).equals(pngSignature)) return 'image/png'
  if (bytes.subarray(0, 3).equals(jpegSignature)) return 'image/jpeg'
  if (bytes.toString('ascii', 0, 4) === 'RIFF' && bytes.toString('ascii', 8, 12) === 'WEBP') return 'image/webp'
  throw new Error('Choose a JPEG, PNG, or WebP image.')
}

async function readImage (path) {
  const file = await open(path, constants.O_RDONLY | constants.O_NONBLOCK)
  try {
    const stat = await file.stat()
    const { size } = stat
    if (!stat.isFile() || size < 1 || size > maxBytes) {
      throw new Error('Choose an image file up to 20 MiB.')
    }
    const buffer = Buffer.alloc(size + 1)
    let offset = 0
    while (offset < buffer.length) {
      const { bytesRead } = await file.read(buffer, offset, buffer.length - offset, offset)
      if (!bytesRead) break
      offset += bytesRead
    }
    if (offset !== size) throw new Error('The image changed while it was being read.')
    const bytes = buffer.subarray(0, size)
    return {
      bytes,
      contentType: contentTypeOf(bytes),
      byteSize: size,
      sha256: createHash('sha256').update(bytes).digest('hex')
    }
  } finally {
    await file.close()
  }
}

async function readIntent () {
  let input = ''
  for await (const chunk of process.stdin) {
    input += chunk
    if (input.length > 16384) throw new Error('Invalid upload instructions.')
  }
  return JSON.parse(input)
}

async function main () {
  const [action, path] = process.argv.slice(2)
  if (!path || !['inspect', 'put'].includes(action)) throw new Error('Choose an image file to inspect or upload.')
  const { bytes, contentType, byteSize, sha256 } = await readImage(path)
  if (action === 'inspect') {
    console.log(JSON.stringify({ contentType, byteSize, sha256 }))
    return
  }

  const intent = await readIntent()
  const url = new URL(intent.uploadUrl)
  if (url.protocol !== 'https:' || url.username || url.password || url.hash ||
      intent.sha256 !== sha256 || intent.requiredHeaders?.['Content-Type'] !== contentType) {
    throw new Error('The upload instructions do not match the selected image.')
  }
  const response = await fetch(url, {
    method: 'PUT',
    headers: { 'Content-Type': contentType, 'Content-Length': String(byteSize) },
    body: bytes,
    redirect: 'error',
    signal: AbortSignal.timeout(90_000)
  })
  const etag = response.headers.get('etag')
  await response.body?.cancel()
  if (!response.ok || !etag) throw new Error(`The image transfer failed (HTTP ${response.status}).`)
  console.log(JSON.stringify({ etag }))
}

main().catch(error => {
  // Network errors can include the signed URL. Return only safe, actionable text.
  const message = error && /^(Choose|The image|Invalid upload|The upload instructions) /.test(error.message)
    ? error.message
    : 'Could not transfer the selected image.'
  console.error(message)
  process.exitCode = 1
})
