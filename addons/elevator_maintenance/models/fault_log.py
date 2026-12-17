import logging

import requests

from odoo import fields, models

_logger = logging.getLogger(__name__)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"


class ElevatorFaultLog(models.Model):
    _name = "elevator.fault.log"
    _description = "Elevator Fault Log"
    _order = "date desc, id desc"
    _rec_name = "fault_code"

    elevator_id = fields.Many2one("elevator.elevator", required=True, ondelete="cascade", index=True)
    date = fields.Datetime(default=fields.Datetime.now, required=True)
    fault_code = fields.Char(required=True)
    message = fields.Text()
    request_id = fields.Many2one("maintenance.request", string="Maintenance Request", readonly=True)
    ai_diagnosis = fields.Text(string="AI Diagnosis", readonly=True)

    def _create_maintenance_request(self):
        """Link each fault to an open maintenance request, creating one if needed."""
        Request = self.env["maintenance.request"]
        for log in self:
            elevator = log.elevator_id
            request = Request.search([
                ("elevator_id", "=", elevator.id),
                ("stage_id.done", "=", False),
            ], limit=1)
            if not request:
                request = Request.create({
                    "name": f"[{log.fault_code}] {elevator.name}",
                    "elevator_id": elevator.id,
                    "maintenance_type": "corrective",
                    "description": log.message or "",
                })
            log.request_id = request

    def _ai_diagnose(self):
        """Ask Claude for a likely cause and first checks for the technician.

        Skipped silently when no API key is configured, so the module works
        without AI. Errors are logged and never block the API call.
        """
        params = self.env["ir.config_parameter"].sudo()
        api_key = params.get_param("elevator.anthropic_api_key")
        if not api_key:
            return
        model = params.get_param("elevator.anthropic_model", "claude-haiku-5-5")

        for log in self:
            history = self.search([
                ("elevator_id", "=", log.elevator_id.id),
                ("id", "!=", log.id),
            ], limit=5)
            history_text = "\n".join(
                f"- {h.date}: {h.fault_code} {h.message or ''}" for h in history
            ) or "No previous faults."
            prompt = (
                "You assist elevator maintenance technicians in Iraq.\n"
                f"Elevator: {log.elevator_id.name} ({log.elevator_id.floors} floors)\n"
                f"New fault code: {log.fault_code}\n"
                f"Device message: {log.message or 'none'}\n"
                f"Recent fault history:\n{history_text}\n\n"
                "In Arabic, in at most 5 short lines: give the most likely cause, "
                "what the technician should check first, and whether the elevator "
                "should be taken out of service until inspected."
            )
            try:
                response = requests.post(
                    ANTHROPIC_URL,
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": model,
                        "max_tokens": 400,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=30,
                )
                response.raise_for_status()
                text = "".join(
                    block.get("text", "")
                    for block in response.json().get("content", [])
                    if block.get("type") == "text"
                ).strip()
            except Exception:
                _logger.exception("AI diagnosis failed for fault log %s", log.id)
                continue

            if text:
                log.ai_diagnosis = text
                if log.request_id:
                    log.request_id.message_post(body=f"AI diagnosis:\n{text}")
