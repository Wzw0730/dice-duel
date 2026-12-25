## 音效管理 autoload：程序合成 WAV 播放（多通道池）
extends Node

var _streams := {}
var _players: Array = []
var muted := false


func _ready() -> void:
	var names := ["roll", "attack", "shield", "heal", "win", "lose", "click", "keep",
		"cup_place", "cup_shake", "cup_reveal"]
	for n in names:
		var path := "res://assets/audio/%s.wav" % n
		if ResourceLoader.exists(path):
			_streams[n] = load(path)
	for i in 6:
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_players.append(p)
	muted = GameState.muted   # 启动时应用静音记忆（GameState 先于本节点加载）


func set_muted(on: bool) -> void:
	muted = on


func play(name: String, volume_db: float = 0.0) -> void:
	if muted or not _streams.has(name):
		return
	for p in _players:
		if not p.playing:
			p.stream = _streams[name]
			p.volume_db = volume_db
			p.play()
			return
	# 全占用时抢占第一个
	_players[0].stream = _streams[name]
	_players[0].volume_db = volume_db
	_players[0].play()
