
from manim import *

class BoxMeasurement(ThreeDScene):
    def construct(self):
        # 1. Setup Axes and Room
        axes = ThreeDAxes()
        room = Cube(side_length=2, fill_opacity=0.1, stroke_width=2)
        room.shift(OUT + RIGHT + UP) # Center it in the positive octant
        
        self.set_camera_orientation(phi=75 * DEGREES, theta=-45 * DEGREES)
        self.add(axes, room)
        self.begin_ambient_camera_rotation(rate=0.1)
        
        # 2. Add Sensors (Autonics placement)
        sensor_x = Cylinder(radius=0.05, height=0.2, fill_color=ORANGE).rotate(90*DEGREES, axis=UP).move_to([2, 1, 1])
        sensor_y = Cylinder(radius=0.05, height=0.2, fill_color=ORANGE).rotate(90*DEGREES, axis=RIGHT).move_to([1, 2, 1])
        sensor_z = Cylinder(radius=0.05, height=0.2, fill_color=ORANGE).move_to([1, 1, 2])
        
        self.play(FadeIn(sensor_x), FadeIn(sensor_y), FadeIn(sensor_z))
        self.wait(1)

        # 3. Add the Box (Dimensions: L=0.6, W=0.8, H=0.5)
        box = Box(width=0.6, height=0.8, depth=0.5, fill_color=BLUE, fill_opacity=0.6)
        # Shift to align corner at (0,0,0)
        box.move_to([0.3, 0.4, 0.25]) 
        
        self.play(DrawBorderThenFill(box))
        self.wait(1)

        # 4. Laser Measurements
        laser_x = Line3D(start=[2, 1, 1], end=[0.6, 1, 1], color=RED)
        laser_y = Line3D(start=[1, 2, 1], end=[1, 0.8, 1], color=RED)
        laser_z = Line3D(start=[1, 1, 2], end=[1, 1, 0.5], color=RED)
        
        self.play(Create(laser_x), Create(laser_y), Create(laser_z))
        
        # 5. Display Dimensions
        label = Text("Box: 0.6m x 0.8m x 0.5m", font_size=24).to_corner(UL)
        self.add_fixed_in_frame_mobjects(label)
        self.play(Write(label))
        self.wait(5)
