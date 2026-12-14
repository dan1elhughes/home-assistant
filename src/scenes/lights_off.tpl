name: Lights off
icon: mdi:ceiling-light-multiple-outline
entities:
  group.ceiling_lights: off

  {% for room in rooms -%}
  {% if room.lights -%}
  {{ room.lights }}: off
  {% endif -%}
  {% endfor %}
