"""
core — framework-neutral business logic for the SAP Migration Cockpit Error Resolution Agent.

No imports from sap_cloud_sdk, a2a, langchain, or any SAP BTP framework.
Can be used standalone, with the bundled MCP server, or wired into any agent framework.

Public surface
--------------
  from core.log_parser        import parse_log, sanitise_log_text
  from core.input_validator   import validate_inputs, auto_detect_migration_object
  from core.check_configuration import check_configuration, get_data_source
  from core.artefact_guard    import validate_report_citations
  from core.report_generator  import generate_report, export_as_text, export_as_docx
  from core.odata_dispatcher  import dispatch_odata_check
  from core.odata_client      import S4ODataClient
"""
