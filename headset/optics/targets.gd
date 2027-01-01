extends RefCounted

const NEAR_COLOR := Color(0.08, 1.0, 0.81)
const GRID := Color(0.17, 0.42, 0.8)
const SUN := Color(1.0, 0.65, 0.16)
var mesh := ImmediateMesh.new()


func point(v: Vector3, color: Color, distant: bool) -> void:
	mesh.surface_set_color(color)
	mesh.surface_set_uv(Vector2(float(distant), 0))
	mesh.surface_add_vertex(v)


func stripe(a: Vector3, b: Vector3, width: float, color: Color, distant := false) -> void:
	# Split long lines so the radial test can bend them between endpoints.
	var edge := (b - a).cross(Vector3.BACK).normalized() * width * 0.5
	var count := maxi(1, ceili(a.distance_to(b) / (-a.z * 0.045)))
	for i in count:
		var u := a.lerp(b, float(i) / count)
		var v := a.lerp(b, float(i + 1) / count)
		for vertex in [u-edge, u+edge, v+edge, v+edge, v-edge, u-edge]:
			point(vertex, color, distant)


func build() -> ImmediateMesh:
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(-14, 15):
		var u := i * 0.25
		if i != 0:
			stripe(Vector3(u,-2,-2), Vector3(u,2,-2), 0.005, GRID)
		if absi(i) <= 8 and i != 0:
			stripe(Vector3(-3.5,u,-2), Vector3(3.5,u,-2), 0.005, GRID)
	stripe(Vector3(-190,0,-100), Vector3(190,0,-100), 0.63, SUN, true)
	stripe(Vector3(0,-18,-100), Vector3(0,18,-100), 0.5, SUN, true)
	for i in range(-45, 45):
		var h1 := 22.0 + sin(i * 0.63)*7 + cos(i * 1.13)*5
		var h2 := 22.0 + sin((i+1) * 0.63)*7 + cos((i+1) * 1.13)*5
		stripe(Vector3(i*4,h1,-100), Vector3((i+1)*4,h2,-100), 0.6, SUN, true)
	for side in [-1.0, 1.0]:
		var x: float = side * 0.19
		stripe(Vector3(x,-0.18,-0.5), Vector3(x,0.21,-0.5), 0.005, NEAR_COLOR)
		for y in range(-3, 5):
			stripe(Vector3(x-0.012,y*0.05,-0.5), Vector3(x+0.012,y*0.05,-0.5), 0.002, NEAR_COLOR)
		# Split sight at 0.5 m and 2 m, aligned to the distant cross at recenter.
		stripe(Vector3(0,side*0.025,-0.5), Vector3(0,side*0.055,-0.5), 0.003, NEAR_COLOR)
		stripe(Vector3(side*0.05,0,-2), Vector3(side*0.2,0,-2), 0.014, Color.WHITE)
	mesh.surface_end()
	return mesh
