extends CanvasLayer
## What is drawn over the scene: the step-back arrow, the hint button, the inventory slots and the caption.
## Everything here can be worked with the mouse alone.

signal back_pressed
signal hint_pressed
signal slot_pressed(item: String)

const BRASS := Color(0.78, 0.6, 0.3)
const DARK := Color(0.035, 0.03, 0.028, 0.86)

var _caption: Label
var _caption_until := 0.0
var _back: Button
var _hint: Button
var _slots: VBoxContainer
var _items := {}
var _now := 0.0


func _ready() -> void:
	layer = 2
	var root := Control.new()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	_back = _disc("←", "Step back")
	root.add_child(_back)
	_back.position = Vector2(24, 24)
	_back.pressed.connect(func(): back_pressed.emit())
	_back.visible = false

	_hint = _disc("?", "Hint")
	root.add_child(_hint)
	_hint.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_KEEP_SIZE, 24)
	_hint.pressed.connect(func(): hint_pressed.emit())

	_slots = VBoxContainer.new()
	root.add_child(_slots)
	_slots.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT, Control.PRESET_MODE_MINSIZE, 24)
	_slots.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_slots.grow_vertical = Control.GROW_DIRECTION_BOTH
	_slots.add_theme_constant_override("separation", 14)
	_slots.mouse_filter = Control.MOUSE_FILTER_IGNORE

	_caption = Label.new()
	root.add_child(_caption)
	_caption.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_caption.offset_left = 160
	_caption.offset_right = -160
	_caption.offset_top = -130
	_caption.offset_bottom = -50
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_caption.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_caption.add_theme_font_size_override("font_size", 26)
	_caption.add_theme_color_override("font_color", Color(0.96, 0.9, 0.78))
	_caption.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_caption.add_theme_constant_override("shadow_offset_x", 0)
	_caption.add_theme_constant_override("shadow_offset_y", 2)
	_caption.add_theme_constant_override("shadow_outline_size", 8)
	_caption.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caption.modulate.a = 0.0


func _box(fill: Color, edge: Color, r: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = edge
	s.set_border_width_all(2)
	s.set_corner_radius_all(r)
	s.anti_aliasing = true
	return s


func _disc(glyph: String, tip: String) -> Button:
	var b := Button.new()
	b.text = glyph
	b.tooltip_text = tip
	b.custom_minimum_size = Vector2(56, 56)
	b.size = Vector2(56, 56)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_size_override("font_size", 28)
	b.add_theme_color_override("font_color", BRASS.lightened(0.3))
	b.add_theme_color_override("font_hover_color", Color(1, 0.92, 0.75))
	b.add_theme_stylebox_override("normal", _box(DARK, BRASS.darkened(0.25), 28))
	b.add_theme_stylebox_override("hover", _box(DARK.lightened(0.08), BRASS.lightened(0.2), 28))
	b.add_theme_stylebox_override("pressed", _box(DARK.lightened(0.14), BRASS.lightened(0.35), 28))
	return b


func caption(text: String, seconds := 6.0) -> void:
	_caption.text = text
	_caption_until = _now + seconds


func set_back(on: bool) -> void:
	_back.visible = on


func add_item(item: String, icon: Texture2D, label: String) -> void:
	if _items.has(item):
		return
	var b := Button.new()
	b.custom_minimum_size = Vector2(84, 84)
	b.focus_mode = Control.FOCUS_NONE
	b.tooltip_text = label
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.icon = icon
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_stylebox_override("normal", _box(DARK, BRASS.darkened(0.25), 42))
	b.add_theme_stylebox_override("hover", _box(DARK.lightened(0.08), BRASS.lightened(0.2), 42))
	b.add_theme_stylebox_override("pressed", _box(DARK.lightened(0.14), BRASS.lightened(0.35), 42))
	b.pressed.connect(func(): slot_pressed.emit(item))
	_slots.add_child(b)
	_items[item] = b


func set_active(item: String, on: bool) -> void:
	if _items.has(item):
		var edge := Color(0.55, 0.8, 1.0) if on else BRASS.darkened(0.25)
		_items[item].add_theme_stylebox_override("normal", _box(DARK, edge, 42))


## True when the pointer is over a button, so the scene under it is left alone.
func over_ui(_at: Vector2) -> bool:
	var h := get_viewport().gui_get_hovered_control()
	return h is Button


func _process(dt: float) -> void:
	_now += dt
	var want := 1.0 if _now < _caption_until else 0.0
	_caption.modulate.a = move_toward(_caption.modulate.a, want, dt * (4.0 if want > 0.5 else 1.5))
