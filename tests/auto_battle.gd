## 自动对战测试：加载战斗场景，玩家回合自动结束回合，观察 AI 回合是否正常流转
extends Node

var battle: Node
var t := 0.0
var last_state := ""


func _ready() -> void:
	GameState.endless = false
	GameState.diff_index = 0
	GameState.picked = ["sword", "knight", "greedy"]
	var scene: PackedScene = load("res://scenes/main/battle_screen.tscn")
	battle = scene.instantiate()
	add_child(battle)
	print("[TEST] battle ready")


func _process(delta: float) -> void:
	t += delta
	if t < 1.0:
		return
	t = 0.0
	var state := "turn=%s busy=%s over=%s rolls=%d rolls_ai=%d hp=%d/%d ai_hp=%d/%d" % [
		battle.turn, battle.busy, battle.over, battle.rolls, battle.rolls_ai,
		battle.player["hp"], battle.player["max_hp"],
		battle.ai["hp"], battle.ai["max_hp"]]
	if state != last_state:
		print("[TEST] %.1fs %s" % [Time.get_ticks_msec() / 1000.0, state])
		last_state = state
	# 玩家回合且空闲 → 直接结束回合，把主动权交给 AI
	if battle.turn == "player" and not battle.busy and not battle.over:
		print("[TEST] player turn → call _on_end()")
		battle._on_end()
	# 40 秒后强制退出
	if Time.get_ticks_msec() > 40000:
		print("[TEST] TIMEOUT — 强制退出")
		get_tree().quit()
