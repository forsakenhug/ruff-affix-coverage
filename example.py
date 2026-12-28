def strip_marker(record: bytes) -> bytes:
    if record.startswith(b"DAT\x00"):
        record = record[4:]
    if record.endswith(b"\r\n"):
        record = record[:-2]
    if record.startswith(b"KEEP"):
        record = record[2:]
    return record
