"""Online AI Timetable Assistant.

Uses Python's standard library (urllib) to call either the Gemini REST API or
OpenAI Chat Completions API. The AI NEVER directly modifies the timetable:
it returns a structured edit proposal that the Scheduler validates first.
"""

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from .timetable import Timetable


class AIAssistantError(Exception):
    """Raised when the online AI request fails or returns invalid output."""


class AIAssistant:
    """Translates natural-language scheduling requests into structured proposals."""

    def __init__(
        self,
        provider: str = "gemini",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        self.provider = provider.strip().lower()
        self.timeout = timeout

        if self.provider == "gemini":
            self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
            self.model = model or "gemini-2.0-flash"
        elif self.provider == "openai":
            self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "").strip()
            self.model = model or "gpt-4o-mini"
        else:
            raise ValueError("Provider must be 'gemini' or 'openai'.")

    def _build_system_prompt(
        self,
        timetable: Timetable,
        rooms: List[str],
        instructors: List[Dict[str, str]],
    ) -> str:
        entries_summary = [
            {
                "entry_id": e.entry_id,
                "course_code": e.course_code,
                "session_type": e.session_type,
                "section": e.section,
                "instructor_id": e.instructor_id,
                "room_number": e.room_number,
                "day": e.day,
                "time_slot": e.time_slot,
            }
            for e in timetable.entries
        ]
        return (
            "You are a university timetable assistant. "
            "Given the user's natural-language edit request and the current schedule, "
            "respond with ONLY a valid JSON object (no markdown fences, no extra prose) "
            "using this exact schema:\n"
            "{\n"
            '  "entry_id": "<existing entry_id to modify>",\n'
            '  "day": "<target day from valid days>",\n'
            '  "time_slot": "<target time_slot from valid slots>",\n'
            '  "room_number": "<target room_number from valid rooms>",\n'
            '  "instructor_id": "<target instructor_id>",\n'
            '  "explanation": "<short 1-sentence summary of the proposed change>"\n'
            "}\n"
            f"Valid days: {timetable.days}\n"
            f"Valid time slots: {timetable.time_slots}\n"
            f"Valid rooms: {rooms}\n"
            f"Valid instructors: {instructors}\n"
            f"Current entries: {json.dumps(entries_summary)}"
        )

    @staticmethod
    def parse_response(raw_text: str) -> Dict[str, Any]:
        """Extract and validate a JSON proposal object from the AI response."""
        cleaned = raw_text.strip()
        # Strip optional ```json ... ``` wrappers if the model includes them.
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1)
        elif not cleaned.startswith("{"):
            brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if brace_match:
                cleaned = brace_match.group(0)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AIAssistantError(f"AI returned non-JSON response: {raw_text[:200]}") from exc

        required = ("entry_id", "day", "time_slot", "room_number", "instructor_id")
        missing = [key for key in required if not data.get(key)]
        if missing:
            raise AIAssistantError(
                f"AI proposal is missing required fields: {', '.join(missing)}"
            )
        return data

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_prompt}\n\nUser request: {user_prompt}"}],
                }
            ],
            "generationConfig": {"temperature": 0.1},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        try:
            return body["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise AIAssistantError(f"Unexpected Gemini response format: {body}") from exc

    def _call_openai(self, system_prompt: str, user_prompt: str) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise AIAssistantError(f"Unexpected OpenAI response format: {body}") from exc

    def propose_change(
        self,
        user_prompt: str,
        timetable: Timetable,
        rooms: List[str],
        instructors: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Call the online AI API and return a structured edit proposal."""
        if not self.api_key:
            env_name = "GEMINI_API_KEY" if self.provider == "gemini" else "OPENAI_API_KEY"
            raise AIAssistantError(
                f"No API key configured for {self.provider.upper()}. "
                f"Enter your API key in the AI Assistant tab or set {env_name}."
            )
        if not user_prompt.strip():
            raise AIAssistantError("Please enter a scheduling request.")
        if not timetable.entries:
            raise AIAssistantError("Generate a timetable first before requesting AI edits.")

        system_prompt = self._build_system_prompt(timetable, rooms, instructors)
        try:
            if self.provider == "gemini":
                raw = self._call_gemini(system_prompt, user_prompt.strip())
            else:
                raw = self._call_openai(system_prompt, user_prompt.strip())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:300]
            raise AIAssistantError(f"API HTTP error {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise AIAssistantError(
                f"Network error — online AI requires internet access: {exc.reason}"
            ) from exc

        return self.parse_response(raw)
