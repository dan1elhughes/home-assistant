{# Night = after sunset until 08:00. Day = 08:00 until sunset. #}
{% macro night(pad) %}
{{ pad }}- condition: or
{{ pad }}  conditions:
{{ pad }}    - condition: sun
{{ pad }}      after: sunset
{{ pad }}    - condition: time
{{ pad }}      before: "08:00:00"
{%- endmacro -%}

{% macro day(pad) %}
{{ pad }}- condition: not
{{ pad }}  conditions:
{{- night(pad ~ "    ") }}
{%- endmacro -%}

{% macro off_delay(pad, entry, key, default_minutes) %}
{% if entry[key] -%}
{{ pad }}for: "{{ '{{' }} states('{{ entry[key] }}') {{ '}}' }}"
{%- else -%}
{{ pad }}for:
{{ pad }}  minutes: {{ default_minutes }}
{%- endif -%}
{%- endmacro -%}

{% macro off_action(pad, entry) %}
{{ pad }}- action: {{ "light.turn_on" if entry.off_brightness else "light.turn_off" }}
{{ pad }}  target:
{{ pad }}    entity_id: {{ entry.light }}
{%- if entry.off_brightness %}
{{ pad }}  data:
{{ pad }}    brightness_pct: {{ entry.off_brightness }}
{%- endif %}
{%- endmacro -%}

{% macro lights(entry) -%}
### {{ entry.name }} ###
- alias: "{{ entry.name }} automatic lights on"
  mode: single
  trigger:
    {%- for sensor in entry.triggers %}
    - platform: state
      entity_id: {{ sensor }}
      to: "on"
    {%- endfor %}
  {%- if entry.night_only %}
  condition:
    {{- night("    ") }}
  {%- endif %}
  action:
    {%- if entry.day_brightness and entry.night_brightness and entry.day_brightness != entry.night_brightness %}
    - choose:
        - conditions:
            {{- night("            ") }}
          sequence:
            - action: light.turn_on
              target:
                entity_id: {{ entry.light }}
              data:
                brightness_pct: {{ entry.night_brightness }}
      default:
        - action: light.turn_on
          target:
            entity_id: {{ entry.light }}
          data:
            brightness_pct: {{ entry.day_brightness }}
    {%- elif entry.day_brightness %}
    - action: light.turn_on
      target:
        entity_id: {{ entry.light }}
      data:
        brightness_pct: {{ entry.day_brightness }}
    {%- else %}
    - action: light.turn_on
      target:
        entity_id: {{ entry.light }}
    {%- endif %}

- alias: "{{ entry.name }} automatic lights off at night"
  mode: single
  trigger:
    {%- for sensor in entry.triggers %}
    - platform: state
      entity_id: {{ sensor }}
      to: "off"
      {{- off_delay("      ", entry, "off_delay_night", 2) }}
    {%- endfor %}
  condition:
    {%- for sensor in entry.triggers %}
    - condition: state
      entity_id: {{ sensor }}
      state: "off"
    {%- endfor %}
    {{- night("    ") }}
    {%- if entry.off_brightness and entry.off_at %}
    - condition: time
      before: "{{ entry.off_at }}"
    {%- endif %}
  action:
    {{- off_action("    ", entry) }}
{%- if not entry.night_only %}

- alias: "{{ entry.name }} automatic lights off during the day"
  mode: single
  trigger:
    {%- for sensor in entry.triggers %}
    - platform: state
      entity_id: {{ sensor }}
      to: "off"
      {{- off_delay("      ", entry, "off_delay_day", 5) }}
    {%- endfor %}
  condition:
    {%- for sensor in entry.triggers %}
    - condition: state
      entity_id: {{ sensor }}
      state: "off"
    {%- endfor %}
    {{- day("    ") }}
    {%- if entry.off_brightness and entry.off_at %}
    - condition: time
      before: "{{ entry.off_at }}"
    {%- endif %}
  action:
    {{- off_action("    ", entry) }}
{%- endif %}
{%- if entry.sunset %}

- alias: "{{ entry.name }} automatic lights on at sunset"
  mode: single
  trigger:
    - platform: sun
      event: sunset
  action:
    - action: light.turn_on
      target:
        entity_id: {{ entry.light }}
      data:
        brightness_pct: {{ entry.sunset }}
{%- endif %}
{%- if entry.off_at %}

- alias: "{{ entry.name }} automatic lights off at {{ entry.off_at }}"
  mode: single
  trigger:
    - platform: time
      at: "{{ entry.off_at }}"
  {%- if entry.night_only %}
  condition:
    {{- night("    ") }}
  {%- endif %}
  action:
    - action: light.turn_off
      target:
        entity_id: {{ entry.light }}
{%- endif %}
{% endmacro -%}

{% for entry in automatic_lights -%}
{{ lights(entry) }}
{% endfor %}
