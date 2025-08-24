import os, json, random
from modules import perlin
from pathlib import Path as path
DIR = path(__file__).parent.absolute()

class Biome:
    def __init__(self, name, heat, humidity, height, color, resources):
        self.name = name
        self.heat = (heat*2)-1
        self.humidity = (humidity*2)-1
        self.height = (height*2)-1
        self.color = tuple(color)
        self.resources = resources

class Planet:
    def __init__(self, name, seed, noise, gravity, pressure, radiation, biomes, day_cycle, atmosphere):
        self.name = name
        with open(f"{DIR}/../data/planets/noise/{noise}.json", "r") as file:
            self.noise = json.load(file)
        if seed == False:
            self.noise["seed"] = random.randint(0, (2**63)-1)
        else:
            self.noise["seed"] = seed
        self.gravity = gravity
        self.pressure = pressure
        self.radiation = radiation
        self.biomes = biomes
        self.day_cycle = day_cycle
        self.atmosphere = atmosphere

def biomeloader():
    global biome
    global planet
    biome = {}
    planet = {}
    for biomes in os.listdir(f"{DIR}/../data/biomes"):
        with open(f"{DIR}/../data/biomes/{biomes}", "r") as file:
            data = json.load(file)
        biome[data["name"]] = Biome(**data)
    for planets in os.listdir(f"{DIR}/../data/planets"):
        if not planets.endswith(".json"): continue
        with open(f"{DIR}/../data/planets/{planets}", "r") as file:
            data = json.load(file)
        planet[data["name"]] = Planet(**data)
biomeloader()

def worldgen(planet_input):
    planet_input = planet[planet_input]
    perlin_inputs = planet_input.noise
    biomes = []
    for biome_input in planet_input.biomes:
        biomes.append(biome[biome_input])

    size = perlin_inputs["size"]
    heat_map = perlin.perlin(**perlin_inputs)
    perlin_inputs["seed"]+=1
    humidity_map = perlin.perlin(**perlin_inputs)
    perlin_inputs["seed"]+=1
    height_map = perlin.perlin(**perlin_inputs)

    world_colormap = []
    world = []
    for y in range(size):
        row_colormap = []
        row = []
        for x in range(size):
            heat = heat_map[x][y]
            humidity = humidity_map[x][y]
            height = height_map[x][y]
            best_biome = min(biomes, key=lambda b: (b.heat - heat)**2 + (b.humidity - humidity)**2 + (b.height - height)**2)
            row_colormap.append(best_biome.color)
            row.append(best_biome.name)
        world_colormap.append(row_colormap)
        world.append(row)
    with open(f"{DIR}/world.json", "w") as file:
        json.dump(world, file)
    return world_colormap
