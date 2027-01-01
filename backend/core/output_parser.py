
from dataclasses import dataclass, field
from enum import Enum
import json
import re
from typing import Any, Optional


class OutputType(str, Enum):
    """Supported normalized output types produced by agents."""

    EXPLANATION = "explanation"
    CODE = "code"
    FILE_PROPOSAL = "file_proposal"
    REPORT = "report"
    UNKNOWN = "unknown"


@dataclass
class ParsedOutput:
    """Normalized representation of a single parsed agent output item."""

    agent_id: str
    output_type: OutputType
    summary: str
    file_path: Optional[str] = None
    content: str = ""
    language: Optional[str] = None
    validation_status: str = "valid"
    warnings: list[str] = field(default_factory=list)
    raw_output: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "output_type": self.output_type.value,
            "summary": self.summary,
            "file_path": self.file_path,
            "content": self.content,
            "language": self.language,
            "validation_status": self.validation_status,
            "warnings": list(self.warnings),
        }


# Matches fenced markdown code blocks: ```language\ncontent\n```
_CODE_BLOCK_PATTERN = re.compile(
    r"```([a-zA-Z0-9_+-]*)[ \t]*\r?\n(.*?)```",
    re.DOTALL,
)

# Matches explicit file path declarations placed before a code block.
_FILE_HEADER_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:file(?:\s+path)?\s*[:\-]\s*`?([a-zA-Z0-9_.:/\\-]+)`?|(?:`([^`\r\n]+)`|#{1,6}\s+`?([a-zA-Z0-9_./\\-]+\.[a-zA-Z0-9]+)`?|([a-zA-Z0-9_./\\-]+\.[a-zA-Z0-9]+)))\s*[:\-]?\s*$",
    re.IGNORECASE,
)


class OutputParser:
    """
    Safely parses raw agent text into structured ParsedOutput records.

    Treats all model-generated paths and content as untrusted input.
    Never writes files or executes commands.
    """

    def parse(self, agent_id: str, raw_output: Any) -> list[ParsedOutput]:
        """Parse raw agent output into one or more normalized ParsedOutput items."""

        if not isinstance(raw_output, str) or not raw_output.strip():
            return [
                ParsedOutput(
                    agent_id=agent_id,
                    output_type=OutputType.UNKNOWN,
                    summary="Empty or non-string agent response.",
                    validation_status="invalid",
                    warnings=["Agent output was empty or malformed."],
                    raw_output="" if raw_output is None else str(raw_output),
                )
            ]

        text = raw_output.strip()

        # Check for unclosed code fence (incomplete response).
        fence_count = text.count("```")
        global_warnings: list[str] = []
        if fence_count % 2 != 0:
            global_warnings.append("Unclosed code block detected (incomplete response).")

        # Attempt structured JSON parsing first if the whole response looks like JSON.
        if text.startswith("{") or text.startswith("["):
            json_items = self._try_parse_json(agent_id, text)
            if json_items is not None:
                return json_items

        matches = list(_CODE_BLOCK_PATTERN.finditer(text))
        if len(matches) == 1:
            match = matches[0]
            language = match.group(1).strip().lower()
            if language == "json":
                json_items = self._try_parse_json(agent_id, match.group(2).strip())
                if json_items is not None:
                    return json_items
        if not matches:
            output_type = (
                OutputType.REPORT
                if any(marker in text.lower() for marker in ("report", "summary:", "findings:"))
                else OutputType.EXPLANATION
            )
            status = "warning" if global_warnings else "valid"
            return [
                ParsedOutput(
                    agent_id=agent_id,
                    output_type=output_type,
                    summary=self._make_summary(text),
                    content=text,
                    validation_status=status,
                    warnings=global_warnings,
                    raw_output=text,
                )
            ]

        results: list[ParsedOutput] = []
        previous_end = 0

        for match in matches:
            preceding_text = text[previous_end:match.start()].strip()
            language = match.group(1).strip().lower() or None
            code_content = match.group(2).strip()
            previous_end = match.end()

            warnings = list(global_warnings)
            file_path = self._extract_file_path(preceding_text)
            validation_status = "valid"

            if not code_content:
                warnings.append("Code block is empty.")
                validation_status = "warning"

            if file_path is not None:
                path_warning = self._validate_file_path(file_path)
                if path_warning:
                    warnings.append(path_warning)
                    validation_status = "invalid"
                    output_type = OutputType.CODE
                else:
                    output_type = OutputType.FILE_PROPOSAL
            else:
                output_type = OutputType.CODE

            summary = (
                f"Proposed file: {file_path}"
                if file_path and output_type == OutputType.FILE_PROPOSAL
                else self._make_summary(preceding_text or code_content)
            )

            results.append(
                ParsedOutput(
                    agent_id=agent_id,
                    output_type=output_type,
                    summary=summary,
                    file_path=file_path,
                    content=code_content,
                    language=language,
                    validation_status=validation_status,
                    warnings=warnings,
                    raw_output=match.group(0),
                )
            )

        return results

    def _try_parse_json(self, agent_id: str, text: str) -> Optional[list[ParsedOutput]]:
        """Parse a JSON object/list describing file proposals if valid."""

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return [
                ParsedOutput(
                    agent_id=agent_id,
                    output_type=OutputType.UNKNOWN,
                    summary="Malformed JSON output.",
                    content=text,
                    validation_status="invalid",
                    warnings=["Output started like JSON but could not be parsed."],
                    raw_output=text,
                )
            ]

        entries = data if isinstance(data, list) else [data]
        results: list[ParsedOutput] = []

        for entry in entries:
            if not isinstance(entry, dict):
                results.append(
                    ParsedOutput(
                        agent_id=agent_id,
                        output_type=OutputType.UNKNOWN,
                        summary="Unsupported JSON entry format.",
                        validation_status="invalid",
                        warnings=["Expected a JSON object for each output entry."],
                        raw_output=str(entry),
                    )
                )
                continue

            file_path = entry.get("file_path")
            content = entry.get("content", "")
            language = entry.get("language")
            summary = str(entry.get("summary") or "Structured agent output")
            warnings: list[str] = []
            validation_status = "valid"

            if file_path is not None:
                if not isinstance(file_path, str) or not file_path.strip():
                    warnings.append("Missing or empty file_path.")
                    validation_status = "invalid"
                    output_type = OutputType.UNKNOWN
                else:
                    path_warning = self._validate_file_path(file_path)
                    if path_warning:
                        warnings.append(path_warning)
                        validation_status = "invalid"
                        output_type = OutputType.CODE
                    else:
                        output_type = OutputType.FILE_PROPOSAL
            else:
                output_type = OutputType.EXPLANATION

            if output_type == OutputType.FILE_PROPOSAL and not str(content).strip():
                warnings.append("Proposed file content is empty.")
                validation_status = "warning"

            results.append(
                ParsedOutput(
                    agent_id=agent_id,
                    output_type=output_type,
                    summary=summary,
                    file_path=file_path if isinstance(file_path, str) else None,
                    content=str(content),
                    language=str(language) if language else None,
                    validation_status=validation_status,
                    warnings=warnings,
                    raw_output=text,
                )
            )

        return results

    @staticmethod
    def _extract_file_path(preceding_text: str) -> Optional[str]:
        """Extract a target file path from the text immediately before a code block."""

        if not preceding_text:
            return None

        last_lines = "\n".join(preceding_text.splitlines()[-3:])
        match = _FILE_HEADER_PATTERN.search(last_lines)
        if not match:
            return None

        for group in match.groups():
            if group:
                return group.strip()

        return None

    @staticmethod
    def _validate_file_path(file_path: str) -> Optional[str]:
        """Return an error warning string if the proposed file path is unsafe."""

        if "\x00" in file_path:
            return f"Unsafe file path containing null byte: '{file_path}'."

        normalized = file_path.replace("\\", "/")

        if normalized.startswith("/") or re.match(r"^[a-zA-Z]:/", normalized):
            return f"Unsafe absolute file path rejected: '{file_path}'."

        parts = normalized.split("/")
        if ".." in parts:
            return f"Unsafe path traversal rejected: '{file_path}'."

        return None

    @staticmethod
    def _make_summary(text: str, max_length: int = 120) -> str:
        """Create a short single-line summary from text."""

        first_line = next(
            (line.strip() for line in text.splitlines() if line.strip()),
            "Agent response",
        )
        if len(first_line) <= max_length:
            return first_line
        return first_line[: max_length - 3].rstrip() + "..."
