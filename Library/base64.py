import ubinascii


def ram_bytes_to_base64(image_bytes):
  """Converts raw image bytes in RAM into a Base64 string chunk by chunk

  to prevent memory crashes on ESP microcontrollers.
  """
  encoded_chunks = []
  chunk_size = 57  # 57 bytes cleanly encodes to 76 base64 characters without newline issues

  length = len(image_bytes)
  for i in range(0, length, chunk_size):
    chunk = image_bytes[i : i + chunk_size]
    b64_chunk = ubinascii.b2a_base64(chunk)
    encoded_chunks.append(b64_chunk.decode("utf-8").strip())

  return "".join(encoded_chunks)