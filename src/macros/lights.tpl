{% macro ids() %}
{% for room in rooms -%}
{% if room.lights -%}
# {{ room.name }}
- {{ room.lights }}
{% endif -%}
{% endfor %}
{% endmacro %}
