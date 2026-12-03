{% for x in dialRemotes %}
- alias: "{{ x.name }}: fan press"
  trigger:
    - platform: device
      domain: zha
      device_id: "{{ x.sr5br_device }}"
      type: remote_button_short_press
      subtype: button_centre
  action:
    - action: fan.turn_on
      target:
        entity_id: {{ x.fan }}
      data:
        percentage: 50

- alias: "{{ x.name }}: lamp rotate"
  mode: queued
  max: 3
  max_exceeded: silent
  trigger:
    - platform: device
      domain: zha
      device_id: "{{ x.sr5br_device }}"
      type: rotary_knob_started_rotating
      subtype: right
      id: right
    - platform: device
      domain: zha
      device_id: "{{ x.sr5br_device }}"
      type: rotary_knob_continued_rotating
      subtype: right
      id: right
    - platform: device
      domain: zha
      device_id: "{{ x.sr5br_device }}"
      type: rotary_knob_started_rotating
      subtype: left
      id: left
    - platform: device
      domain: zha
      device_id: "{{ x.sr5br_device }}"
      type: rotary_knob_continued_rotating
      subtype: left
      id: left
  action:
    - if:
        - condition: template
          value_template: "{% raw %}{{{% endraw %} is_state('{{ x.light }}', 'off') {% raw %}}}{% endraw %}"
      then:
        - action: light.turn_on
          target:
            entity_id: {{ x.light }}
    - action: light.turn_on
      target:
        entity_id: {{ x.light }}
      data:
        brightness_step_pct: "{% raw %}{{ 5 if trigger.id == 'right' else -5 }}{% endraw %}"

- alias: "{{ x.name }}: fan ramp down"
  trigger:
    - platform: time_pattern
      minutes: "/5"
  condition:
    - condition: state
      entity_id: {{ x.fan }}
      state: "on"
  action:
    - variables:
        next: "{% raw %}{{{% endraw %} [state_attr('{{ x.fan }}', 'percentage') - state_attr('{{ x.fan }}', 'percentage_step'), 0] | max {% raw %}}}{% endraw %}"
    - if:
        - condition: template
          value_template: "{% raw %}{{ next <= 0 }}{% endraw %}"
      then:
        - action: fan.turn_off
          target:
            entity_id: {{ x.fan }}
      else:
        - action: fan.set_percentage
          target:
            entity_id: {{ x.fan }}
          data:
            percentage: "{% raw %}{{ next }}{% endraw %}"
{% endfor %}
