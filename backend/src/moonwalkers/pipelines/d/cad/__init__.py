"""CadQuery templates filled from Pipeline D's catalog facts, opened in Blender (decision 0044).

Standalone: it reads a Pipeline D result file and writes a folder; it never builds a twin or stores
anything. ``printed_values``, ``templates``, ``mapping`` and ``build`` run in the backend;
``cad_models`` and ``cad_worker`` run in the CadQuery environment (``MOONWALKERS_CAD_PYTHON``),
and ``blender_import`` inside Blender (``MOONWALKERS_BLENDER``). Guide:
docs/setup/pipeline-d-cad.md.
"""
