"""The model, read from two files of the image. Nothing is downloaded: infra/models.lock.json names them."""

from pathlib import Path

import numpy as np
import onnxruntime
from tokenizers import Tokenizer, Truncation

FOLDER = Path("/model")
# Model, version, precision, length. Numbers of two spaces are never compared.
SPACE = "snowflake-arctic-embed-m-v2.0@95c27414/int8/256"
# The first ones carry the most: the model was taught so. The others are left out.
NUMBERS = 256
# The model was taught with this mark before a question, and nothing before a passage.
QUESTION = "query: "
MOST_TOKENS = 512
THREADS = 2


class Model:
    space = SPACE

    def __init__(self, folder: Path = FOLDER) -> None:
        tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        tokenizer.padding = None
        tokenizer.truncation = None
        self._whole = tokenizer.compile()
        tokenizer.truncation = Truncation(max_length=MOST_TOKENS)
        self._tokens = tokenizer.compile()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads, options.inter_op_num_threads = THREADS, 1
        # Between two texts, no thread keeps the processor busy and no large memory is kept.
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        self._session = onnxruntime.InferenceSession(
            str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def size(self, text: str) -> int:
        return len(self._whole.encode(text, add_special_tokens=False).ids)

    def question(self, text: str) -> list[float]:
        return self._numbers(QUESTION + text)

    def passage(self, text: str) -> list[float]:
        return self._numbers(text)

    def _numbers(self, text: str) -> list[float]:
        """One text at a time: in a group, the others would change its numbers a little."""
        tokens = np.array([self._tokens.encode(text).ids], dtype=np.int64)
        [states] = self._session.run(
            ["token_embeddings"], {"input_ids": tokens, "attention_mask": np.ones_like(tokens)}
        )
        # The first token stands for the whole text.
        meaning = states[0, 0, :NUMBERS]
        numbers: list[float] = (meaning / np.linalg.norm(meaning)).tolist()
        return numbers
