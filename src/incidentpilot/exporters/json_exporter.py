"""JSON report exporter for investigation results.

This module provides the JsonExporter class for serializing investigation
results to formatted JSON files. The exporter uses the result object's
``to_dict()`` method to obtain a dictionary representation and writes
it with proper indentation and UTF-8 encoding.
"""

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class JsonExporter:
    """Export investigation results to formatted JSON.

    This exporter serializes investigation results into human-readable JSON
    files with proper indentation and UTF-8 encoding. It relies on the
    result object's ``to_dict()`` method to obtain the data representation.

    Example::

        result = InvestigationResult(...)
        JsonExporter.export(result, "/path/to/report.json")
    """

    @classmethod
    def export(cls, result: Any, filepath: str) -> bool:
        """Export an investigation result to a JSON file.

        The method calls ``result.to_dict()`` to obtain a dictionary
        representation of the investigation result, then writes it as
        formatted JSON with 2-space indentation.

        Args:
            result: An investigation result object that implements a
                ``to_dict()`` method returning a JSON-serializable dictionary.
            filepath: The output file path for the JSON report.

        Returns:
            True if the export was successful, False otherwise.
        """
        try:
            # Obtain dictionary representation from the result object
            if hasattr(result, "to_dict") and callable(result.to_dict):
                data = result.to_dict()
            else:
                # Fallback: try to use __dict__ or raise an error
                logger.warning(
                    "Result object does not have a to_dict() method. "
                    "Attempting to use __dict__ as fallback."
                )
                data = getattr(result, "__dict__", {})

            # Write formatted JSON
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)

            logger.info("JSON report exported to %s", filepath)
            return True

        except (IOError, OSError) as e:
            logger.error("Failed to write JSON report to %s: %s", filepath, e)
            return False
        except (TypeError, ValueError) as e:
            logger.error(
                "Failed to serialize result to JSON: %s. "
                "Ensure all data in the result is JSON-serializable.",
                e,
            )
            return False
        except Exception as e:
            logger.error("Unexpected error exporting JSON report: %s", e)
            return False
