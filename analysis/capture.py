"""Timing boundary for a prepared, synchronous LiteRT adapter. No engine is created here."""
import hashlib
import time

def measure(submit_and_wait, *, clock=time.monotonic_ns):
    """Adapter must return on actual completion and join/drain callbacks before returning.
    Provide native individual ID events only when their generation boundary is observable.
    Chunks can carry any number of IDs; never assign their timestamp to an individual ID.
    Only call this function during authorized timing, or with synthetic callbacks and clock.
    """
    first_id = last_id = first_chunk = None
    ids = []
    chunks = []

    def on_id(token_id):
        nonlocal first_id,last_id
        at=clock()
        if first_id is None:
            first_id=at
        last_id=at
        ids.append(token_id)

    def on_chunk(text):
        nonlocal first_chunk
        if text:
            if first_chunk is None:
                first_chunk=clock()
            chunks.append(text)

    start=clock()
    native=submit_and_wait(on_id,on_chunk)
    end=clock()
    count=native["output_ids"]
    if ids and len(ids)!=count:
        raise ValueError("native generation count disagrees with individual ID events")
    final=native["output_text"]
    if chunks and "".join(chunks)!=final:
        raise ValueError("streamed text differs from the completed visible response")
    return dict(submit_ns=start,first_chunk_ns=first_chunk,first_id_ns=first_id,
                last_id_ns=last_id,complete_ns=end,input_ids=native["input_ids"],
                output_ids=count,native_prefill_ns=native.get("native_prefill_ns"),
                stop_reason=native["stop_reason"],output_sha256=hashlib.sha256(final.encode()).hexdigest(),
                generated_id_events=ids,output_text=final)
