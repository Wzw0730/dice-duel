## 骰子视图构建助手：把骰子实例渲染成像素风 Control
extends RefCounted
class_name DiceView

const FACE_SIZE := 24

## 武器角标配色：[描边色, 文字色]
## 武器面已整面涂成武器色（红/蓝/黄）+ 黑描边，数字必须与底色强对比：
## 红底、蓝底 → 白字黑边；黄底 → 深字白边
const WEAPON_BADGE := {
	"attack": [Color("141214"), Color("ffffff")],
	"shield": [Color("141214"), Color("ffffff")],
	"heal": [Color("ffffff"), Color("2a1c12")],
}


## 生成一颗骰子的视图节点（meta 存引用，由调用方管理）
## d: 骰子实例字典；size: 显示像素尺寸（默认 44，即 24px 素材近两倍）
static func make_view(d: Dictionary, size: int = 44) -> Control:
	var root := Control.new()
	root.custom_minimum_size = Vector2(size, size)
	root.size = Vector2(size, size)
	root.set_meta("die_ref", d)
	# 随机倾角/散落偏移持久化到骰子数据（视图每次重建，存 dict 才不会闪跳）
	if not d.has("tilt"):
		d["tilt"] = randf_range(-12.0, 12.0)
	if not d.has("ox"):
		d["ox"] = randf_range(-7.0, 7.0)
	if not d.has("oy"):
		d["oy"] = randf_range(-5.0, 5.0)
	root.pivot_offset = Vector2(size, size) / 2.0
	root.rotation_degrees = d["tilt"]

	var tex := TextureRect.new()
	tex.name = "FaceTex"
	tex.stretch_mode = TextureRect.STRETCH_SCALE
	tex.texture = face_texture(d)
	tex.set_anchors_preset(Control.PRESET_FULL_RECT)
	tex.offset_right = 0
	tex.offset_bottom = 0
	root.add_child(tex)

	_update_badge(root, d)
	return root


## 依据当前骰面重建数值/倍率角标（引擎字体渲染，缩放后依然清晰）
static func _update_badge(root: Control, d: Dictionary) -> void:
	for n in ["ValBadge", "MultBadge"]:
		var old: Node = root.get_node_or_null(n)
		if old:
			old.queue_free()
	var f := ComboEngine.cur_face(d)
	if f["type"] == "weapon":
		# 角标配色与彩色底面强对比（见 WEAPON_BADGE）
		var cols: Array = WEAPON_BADGE.get(d["weapon"]["type"], WEAPON_BADGE["attack"])
		var bg: Color = cols[0]
		var fg: Color = cols[1]
		var lbl := _badge(str(d["weapon"]["v"]), bg, fg)
		lbl.name = "ValBadge"
		root.add_child(lbl)
	elif f["type"] == "char":
		var lbl := _badge(DiceDefs.mult_text(d["mult"]), Color(0.15, 0.09, 0.05), Color(1.0, 0.92, 0.75))
		lbl.name = "MultBadge"
		root.add_child(lbl)


static func _badge(text: String, bg: Color, fg: Color) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 9)
	lbl.add_theme_color_override("font_color", fg)
	lbl.add_theme_color_override("font_outline_color", bg)
	lbl.add_theme_constant_override("outline_size", 3)
	lbl.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	lbl.offset_left = -16
	lbl.offset_top = -14
	lbl.offset_right = -1
	lbl.offset_bottom = -1
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return lbl


## 投掷时重新随机落点（散落感：每次掷完位置/倾角都不同）
static func rescatter(d: Dictionary) -> void:
	d["tilt"] = randf_range(-12.0, 12.0)
	d["ox"] = randf_range(-7.0, 7.0)
	d["oy"] = randf_range(-5.0, 5.0)


## 骰面纹理路径
static func face_texture(d: Dictionary) -> Texture2D:
	var f := ComboEngine.cur_face(d)
	var path := ""
	match f["type"]:
		"num":
			path = "res://assets/textures/face_num_%d.png" % f["value"]
		"blank":
			path = "res://assets/textures/face_blank.png"
		"weapon":
			path = "res://assets/textures/face_weapon_%s.png" % d["weapon"]["type"]
		"char":
			path = DiceDefs.char_face_path(d.get("face", "char"))
	return load(path)


## 刷新视图（重投/翻面后调用）
static func refresh(view: Control) -> void:
	var d: Dictionary = view.get_meta("die_ref")
	var tex: TextureRect = view.get_node_or_null("FaceTex")
	if tex:
		tex.texture = face_texture(d)
	_update_badge(view, d)
