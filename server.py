"""
mcp-clinical-tools: MCP server for clinical software development workflows.

Exposes 3 tools to Claude Desktop and any MCP-compatible client:
  1. fhir_resource_generator      - generates sample FHIR resources (Patient, Observation)
  2. medical_abbreviation_lookup  - resolves common clinical abbreviations
  3. iec62304_checklist           - generates IEC 62304 software verification checklist
"""

import json
from datetime import datetime
from typing import Literal
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("mcp-clinical-tools")


# ── TOOL 1: FHIR Resource Generator ───────────────────────────────────────────

@mcp.tool()
def fhir_resource_generator(
    resource_type: Literal["Patient", "Observation", "Device", "DeviceMetric","Encounter"],
    patient_id: str = "patient-001",
    include_narrative: bool = True,
) -> str:
    """
    Generates a sample FHIR R4 resource in JSON format.

    FHIR (Fast Healthcare Interoperability Resources) is the international
    standard for exchanging clinical data between healthcare systems. Each
    resource type represents a specific clinical concept.

    Args:
        resource_type:     The type of FHIR resource to generate.
                           Patient    - patient demographics
                           Observation - vital sign or measurement
                           Device     - a medical device (e.g. Draeger monitor)
                           DeviceMetric - a measurement channel on a device
                           Encounter - a hospital visit or admission
        patient_id:        The patient identifier to embed in the resource.
        include_narrative: If True, includes a human-readable text summary.

    Returns:
        A formatted FHIR R4 JSON string ready for use in development or testing.
    """
    timestamp = datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    resources = {
        "Patient": {
            "resourceType": "Patient",
            "id": patient_id,
            "text": {
                "status": "generated",
                "div": f"<div>Patient record for ID {patient_id}</div>"
            } if include_narrative else None,
            "identifier": [
                {
                    "system": "http://hospital.draeger.com/patients",
                    "value": patient_id
                }
            ],
            "name": [
                {
                    "use": "official",
                    "family": "Müller",
                    "given": ["Hans"]
                }
            ],
            "gender": "male",
            "birthDate": "1975-04-23",
            "active": True
        },

        "Observation": {
            "resourceType": "Observation",
            "id": f"obs-{patient_id}-001",
            "text": {
                "status": "generated",
                "div": "<div>SpO2 measurement observation</div>"
            } if include_narrative else None,
            "status": "final",
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                            "code": "vital-signs",
                            "display": "Vital Signs"
                        }
                    ]
                }
            ],
            "code": {
                "coding": [
                    {
                        "system": "http://loinc.org",
                        "code": "59408-5",
                        "display": "Oxygen saturation in Arterial blood by Pulse oximetry"
                    }
                ],
                "text": "SpO2"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": timestamp,
            "valueQuantity": {
                "value": 98,
                "unit": "%",
                "system": "http://unitsofmeasure.org",
                "code": "%"
            },
            "interpretation": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                            "code": "N",
                            "display": "Normal"
                        }
                    ]
                }
            ]
        },

        "Device": {
            "resourceType": "Device",
            "id": "draeger-infinity-delta-001",
            "text": {
                "status": "generated",
                "div": "<div>Dräger Infinity Delta Patient Monitor</div>"
            } if include_narrative else None,
            "identifier": [
                {
                    "system": "http://draeger.com/devices",
                    "value": "infinity-delta-001"
                }
            ],
            "status": "active",
            "manufacturer": "Drägerwerk AG & Co. KGaA",
            "deviceName": [
                {
                    "name": "Infinity Delta",
                    "type": "manufacturer-name"
                }
            ],
            "modelNumber": "MS18530",
            "type": {
                "coding": [
                    {
                        "system": "http://snomed.info/sct",
                        "code": "706767009",
                        "display": "Patient data recorder"
                    }
                ]
            },
            "patient": {
                "reference": f"Patient/{patient_id}"
            }
        },

        "DeviceMetric": {
            "resourceType": "DeviceMetric",
            "id": "metric-spo2-001",
            "text": {
                "status": "generated",
                "div": "<div>SpO2 measurement channel on Infinity Delta monitor</div>"
            } if include_narrative else None,
            "type": {
                "coding": [
                    {
                        "system": "http://loinc.org",
                        "code": "59408-5",
                        "display": "SpO2"
                    }
                ]
            },
            "source": {
                "reference": "Device/draeger-infinity-delta-001"
            },
            "category": "measurement",
            "measurementPeriod": {
                "frequency": 1,
                "period": 1,
                "periodUnit": "s"
            },
            "operationalStatus": "on"
        },
        
        "Encounter": {
            "resourceType": "Encounter",
            "id": f"enc-{patient_id}-001",
            "status" : "in-progress",
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "class": {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    "code": "IMP",
                    "display": "inpatient encounter"
                }
        }
    }

    resource = resources[resource_type]

    # Remove None values (narrative when disabled)
    if not include_narrative and "text" in resource:
        del resource["text"]

    return json.dumps(resource, indent=2)


# ── TOOL 2: Medical Abbreviation Lookup ───────────────────────────────────────

CLINICAL_ABBREVIATIONS = {
    # Vital signs
    "SpO2":  "Peripheral oxygen saturation — percentage of haemoglobin saturated with oxygen, measured by pulse oximetry. Normal range: 95–100%.",
    "MAP":   "Mean Arterial Pressure — average arterial pressure during one cardiac cycle. Normal range: 70–100 mmHg.",
    "HR":    "Heart Rate — number of heartbeats per minute. Normal adult range: 60–100 bpm.",
    "RR":    "Respiratory Rate — number of breaths per minute. Normal adult range: 12–20 breaths/min.",
    "BP":    "Blood Pressure — expressed as systolic/diastolic (e.g. 120/80 mmHg). Systolic: pressure during heartbeat. Diastolic: pressure between beats.",
    "EtCO2": "End-Tidal CO2 — concentration of CO2 at the end of an exhaled breath. Used to monitor ventilation. Normal range: 35–45 mmHg.",
    "FiO2":  "Fraction of Inspired Oxygen — proportion of oxygen in the gas mixture delivered to a patient. Room air = 0.21 (21%). ICU patients may receive up to 1.0 (100%).",
    "PEEP":  "Positive End-Expiratory Pressure — pressure maintained in the lungs at the end of expiration. Used in mechanical ventilation to keep alveoli open.",
    "SBP":   "Systolic Blood Pressure — peak arterial pressure during cardiac contraction. Normal: <120 mmHg.",
    "DBP":   "Diastolic Blood Pressure — minimum arterial pressure between heartbeats. Normal: <80 mmHg.",

    # Neurological
    "GCS":   "Glasgow Coma Scale — neurological scale measuring conscious state. Score 3–15. 15 = fully conscious. <8 = severe impairment, typically requires ventilation.",
    "ICP":   "Intracranial Pressure — pressure inside the skull. Normal: 5–15 mmHg. Elevated ICP is a medical emergency.",

    # Lab values
    "ABG":   "Arterial Blood Gas — blood test measuring oxygen, CO2, and pH levels in arterial blood. Key for assessing respiratory and metabolic status.",
    "Hb":    "Haemoglobin — protein in red blood cells that carries oxygen. Normal: 12–17 g/dL (varies by sex). Low Hb = anaemia.",
    "WBC":   "White Blood Cell count — measures immune cells. Normal: 4,500–11,000 cells/µL. Elevated WBC may indicate infection.",

    # Clinical context
    "ICU":   "Intensive Care Unit — hospital ward for critically ill patients requiring continuous monitoring and life support.",
    "ECG":   "Electrocardiogram — records electrical activity of the heart. Used to detect arrhythmias, heart attacks, and other cardiac conditions.",
    "NIV":   "Non-Invasive Ventilation — ventilatory support delivered via mask, not intubation. Examples: CPAP, BiPAP.",
    "CPAP":  "Continuous Positive Airway Pressure — constant pressurized airflow to keep airways open. Used for sleep apnoea and respiratory support.",
    "BiPAP": "Bilevel Positive Airway Pressure — delivers two levels of pressure (higher when inhaling, lower when exhaling). Used in respiratory failure.",

    # Regulatory / Software
    "IEC":   "International Electrotechnical Commission — international standards body. IEC 62304 is their standard for medical device software lifecycle.",
    "MDR":   "Medical Device Regulation — EU regulation 2017/745 governing medical devices sold in Europe. Replaced MDD in 2021.",
    "SaMD":  "Software as a Medical Device — software intended to be used for medical purposes without being part of a hardware medical device.",
    "QMS":   "Quality Management System — documented system for managing quality processes. ISO 13485 is the QMS standard for medical devices.",
}


@mcp.tool()
def medical_abbreviation_lookup(
    abbreviation: str,
    include_context: bool = True,
) -> str:
    """
    Resolves common clinical and medical device abbreviations.

    Useful for developers working on clinical software who encounter
    domain-specific terminology in requirements, specifications, or
    during code reviews.

    Args:
        abbreviation:    The clinical abbreviation to look up (case-insensitive).
                         Examples: SpO2, MAP, GCS, PEEP, FiO2, MDR
        include_context: If True, includes clinical context and normal ranges
                         where applicable.

    Returns:
        Full expansion and explanation of the abbreviation, or a helpful
        message if the abbreviation is not found.
    """
    # Case-insensitive lookup
    key = next(
        (k for k in CLINICAL_ABBREVIATIONS if k.lower() == abbreviation.strip().lower()),
        None
    )

    if not key:
        available = ", ".join(sorted(CLINICAL_ABBREVIATIONS.keys()))
        return (
            f"Abbreviation '{abbreviation}' not found in the clinical dictionary.\n\n"
            f"Available abbreviations:\n{available}"
        )

    explanation = CLINICAL_ABBREVIATIONS[key]

    if include_context:
        return f"**{key}** — {explanation}"
    else:
        # Return just the first sentence (the expansion)
        return f"**{key}** — {explanation.split('.')[0]}."


# ── TOOL 3: IEC 62304 Checklist ────────────────────────────────────────────────

IEC62304_CHECKS = {
    "A": {
        "label": "Class A — No injury possible",
        "checks": [
            "[ ] Software requirements are documented",
            "[ ] Software architecture is defined",
            "[ ] Unit tests exist for core logic",
            "[ ] Code has been peer reviewed",
            "[ ] Known defects are documented",
        ]
    },
    "B": {
        "label": "Class B — Non-serious injury possible",
        "checks": [
            "[ ] All Class A requirements met",
            "[ ] Detailed software design documented",
            "[ ] Unit tests cover all requirements",
            "[ ] Integration tests documented and executed",
            "[ ] Software requirements traceability matrix exists",
            "[ ] Each requirement traces to at least one test",
            "[ ] Risk analysis performed for this function",
            "[ ] All identified risks have mitigation measures",
            "[ ] Code review checklist completed and signed off",
        ]
    },
    "C": {
        "label": "Class C — Death or serious injury possible",
        "checks": [
            "[ ] All Class A and B requirements met",
            "[ ] Full traceability: requirement → design → code → test → result",
            "[ ] System-level tests documented and executed",
            "[ ] Regression test suite exists and has been run",
            "[ ] Hazard analysis completed (FMEA or equivalent)",
            "[ ] Every identified hazard has documented mitigation",
            "[ ] Residual risks reviewed and accepted by risk owner",
            "[ ] Independent code review performed (not self-reviewed)",
            "[ ] All test results archived with version reference",
            "[ ] Change control: any modification triggers re-verification",
            "[ ] Software release checklist signed by responsible engineer",
        ]
    }
}


@mcp.tool()
def iec62304_checklist(
    function_name: str,
    safety_class: Literal["A", "B", "C"] = "B",
    include_rationale: bool = True,
) -> str:
    """
    Generates an IEC 62304 software verification checklist for a given function.

    IEC 62304 is the international standard for medical device software
    lifecycle processes. It defines three safety classes (A, B, C) with
    increasing verification requirements based on the potential for harm.

    Class A: No injury or damage to health is possible.
    Class B: Non-serious injury is possible.
    Class C: Death or serious injury is possible.

    Args:
        function_name:    Name of the function or software unit being verified.
        safety_class:     IEC 62304 safety class: A, B, or C.
                          When in doubt, use B. Use C for anything that
                          directly controls drug delivery, ventilation,
                          or alarm thresholds.
        include_rationale: If True, includes a brief explanation of why
                           each class level requires what it does.

    Returns:
        A structured verification checklist in Markdown format.
    """
    class_info = IEC62304_CHECKS[safety_class]
    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        f"## IEC 62304 Verification Checklist",
        f"",
        f"**Function:** `{function_name}`",
        f"**Safety Class:** {safety_class} — {class_info['label']}",
        f"**Generated:** {timestamp}",
        f"",
    ]

    if include_rationale:
        rationale = {
            "A": "Class A software has no direct patient safety impact. Basic documentation and review is sufficient.",
            "B": "Class B software could cause non-serious harm. Full traceability between requirements and tests is required.",
            "C": "Class C software could cause death or serious injury. Maximum rigour required — every decision must be documented, traced, and independently verified.",
        }
        lines += [
            f"**Rationale:** {rationale[safety_class]}",
            "",
        ]

    lines += [
        "### Verification Items",
        "",
    ]
    lines.extend(class_info["checks"])

    lines += [
        "",
        "### Sign-off",
        "",
        "| Role | Name | Date | Signature |",
        "|------|------|------|-----------|",
        "| Developer | | | |",
        "| Reviewer  | | | |",
        "| QA Lead   | | | |",
        "",
        "---",
        f"*Generated by mcp-clinical-tools · IEC 62304:2006+AMD1:2015*",
    ]

    return "\n".join(lines)


# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
