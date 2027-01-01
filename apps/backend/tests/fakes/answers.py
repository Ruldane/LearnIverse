"""What each provider answers when all goes well. A test changes what it wants."""


def anthropic(**over: object) -> dict[str, object]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "a-model",
        "content": [{"type": "text", "text": '{"reply":"ready"}'}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 7, "output_tokens": 3},
        **over,
    }


READY = {"type": "output_text", "text": '{"reply":"ready"}', "annotations": []}
NO = {"type": "refusal", "refusal": "I cannot help with that."}


def message(*content: object, status: str = "completed") -> dict[str, object]:
    return {"type": "message", "id": "msg_1", "role": "assistant", "status": status, "content": list(content)}


def openai(**over: object) -> dict[str, object]:
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 1,
        "model": "a-model",
        "status": "completed",
        "error": None,
        "incomplete_details": None,
        "output": [{"type": "reasoning", "id": "rs_1", "summary": []}, message(READY)],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 127,
            "input_tokens_details": {"cached_tokens": 100, "cache_write_tokens": 20},
            "output_tokens": 3,
            "output_tokens_details": {"reasoning_tokens": 1},
            "total_tokens": 130,
        },
        **over,
    }
