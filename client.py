"""
Test client for mcp-clinical-tools server.
Run: python client.py
"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("=" * 60)
            print("mcp-clinical-tools connected. Available tools:")
            for tool in tools.tools:
                print(f"   * {tool.name}")
            print("=" * 60)

            # Tool 1a: FHIR Patient
            print("\nTOOL 1a: fhir_resource_generator — Patient\n")
            result = await session.call_tool(
                "fhir_resource_generator",
                {"resource_type": "Patient", "patient_id": "patient-042"}
            )
            print(result.content[0].text)

            # Tool 1b: FHIR Observation
            print("\n" + "=" * 60)
            print("\nTOOL 1b: fhir_resource_generator — Observation\n")
            result = await session.call_tool(
                "fhir_resource_generator",
                {"resource_type": "Observation", "patient_id": "patient-042"}
            )
            print(result.content[0].text)

            # Tool 2a: Abbreviation found
            print("\n" + "=" * 60)
            print("\nTOOL 2a: medical_abbreviation_lookup — SpO2\n")
            result = await session.call_tool(
                "medical_abbreviation_lookup",
                {"abbreviation": "SpO2"}
            )
            print(result.content[0].text)

            # Tool 2b: Abbreviation not found
            print("\n" + "=" * 60)
            print("\nTOOL 2b: medical_abbreviation_lookup — unknown\n")
            result = await session.call_tool(
                "medical_abbreviation_lookup",
                {"abbreviation": "XYZ"}
            )
            print(result.content[0].text)

            # Tool 3a: Class B checklist
            print("\n" + "=" * 60)
            print("\nTOOL 3a: iec62304_checklist — Class B\n")
            result = await session.call_tool(
                "iec62304_checklist",
                {
                    "function_name": "calculate_drug_dosage",
                    "safety_class": "B",
                    "include_rationale": True
                }
            )
            print(result.content[0].text)

            # Tool 3b: Class C checklist
            print("\n" + "=" * 60)
            print("\nTOOL 3b: iec62304_checklist — Class C\n")
            result = await session.call_tool(
                "iec62304_checklist",
                {
                    "function_name": "set_ventilation_pressure_limit",
                    "safety_class": "C",
                    "include_rationale": True
                }
            )
            print(result.content[0].text)

            print("\n" + "=" * 60)
            print("All 3 tools working. mcp-clinical-tools is ready.")
            print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
