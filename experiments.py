from world.GridWorld import GridWorld
from agents.BDIAgent import BDIAgent
import matplotlib.pyplot as plt
import random
from global_config import SEED
from communication.Manager import Manager
from communication.Network import Network


random.seed(SEED)

LAYOUT = """
WBWBWBWWWWWRRRRNNNNN
WWWWWWWWWWWWWWWRNNNN
WBWBWBWWWWWWWWWRNNNN
WWWWWWWWWWWRRRRNNNNN
NNNNNNNNNFFNNNNNNNNN
SFFFFFFFFFFFFFFFFFFS
SFFFFFFFFFFFFFFFFFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
FFFFFFFFFFFFFFFFFFFF
FFFCFFFCFFFFCFFFCFFF
FFFFFFFFFFFFFFFFFFFF
"""

world = GridWorld(LAYOUT, agent_starts={1: (19, 19), 2: (19, 18), 3: (19, 17)})

shelves_locations = {shelf.product: pos for pos, shelf in world.shelves.items()}
racks_locations = {prod: pos for pos, rack in world.racks.items() for prod in rack.products}

cart_1_pos = (3, 18)
cart_2_pos = (7, 18)
cart_3_pos = (12, 18)
cart_4_pos = (16, 18)

network = Network()

agent_1 = BDIAgent(1, {"world": world, "position": None, "others": {}, "carrying": None, "shelf_product_locations": shelves_locations,
                       "rack_product_locations": racks_locations}, desires=[], network=network)
agent_2 = BDIAgent(2, {"world": world, "position": None, "others": {}, "carrying": None, "shelf_product_locations": shelves_locations,
                       "rack_product_locations": racks_locations}, desires=[], network=network)
agent_3 = BDIAgent(3, {"world": world, "position": None, "others": {}, "carrying": None, "shelf_product_locations": shelves_locations,
                       "rack_product_locations": racks_locations}, desires=[], network=network)

agents = [agent_1, agent_2, agent_3]

manager_1 = Manager(cart_1_pos, world.carts[cart_1_pos], network)
manager_2 = Manager(cart_2_pos, world.carts[cart_2_pos], network)
manager_3 = Manager(cart_3_pos, world.carts[cart_3_pos], network)
manager_4 = Manager(cart_4_pos, world.carts[cart_4_pos], network)

managers = [manager_1, manager_2, manager_3, manager_4]

order_1 = {"Product 7": 1, "Product 2": 2}
order_2 = {"Product 9": 2, "Product 15": 1}
order_3 = {"Product 1": 1, "Product 3": 1, "Product 5": 1}
order_4 = {"Product 4": 1, "Product 6": 1, "Product 8": 1, "Product 10": 1}
order_5 = {"Product 11": 1, "Product 12": 1, "Product 13": 1, "Product 14": 1}
order_6 = {"Product 16": 1, "Product 17": 1, "Product 18": 1, "Product 19": 1}
order_7 = {"Product 1": 2, "Product 2": 2, "Product 7": 2, "Product 15": 2}
order_8 = {"Product 3": 2, "Product 4": 2, "Product 9": 2, "Product 18": 2}
order_9 = {"Product 5": 2, "Product 6": 2, "Product 12": 2, "Product 20": 2}
order_10 = {"Product 1": 2, "Product 8": 2, "Product 11": 2, "Product 14": 2, "Product 19": 2}
order_11 = {"Product 2": 2, "Product 10": 2, "Product 13": 2, "Product 16": 2, "Product 17": 2}
order_12 = {"Product 3": 2, "Product 5": 2, "Product 12": 2, "Product 25": 2}
order_13 = {"Product 4": 2, "Product 7": 2, "Product 15": 2, "Product 30": 2}
order_14 = {"Product 6": 2, "Product 9": 2, "Product 18": 2, "Product 40": 2}
order_15 = {"Product 8": 2, "Product 11": 2, "Product 20": 2, "Product 50": 2}
order_16 = {"Product 10": 2, "Product 14": 2, "Product 17": 2, "Product 60": 2}
order_17 = {"Product 1": 2, "Product 3": 2, "Product 5": 2, "Product 7": 2, "Product 9": 2}
order_18 = {"Product 2": 2, "Product 4": 2, "Product 6": 2, "Product 8": 2, "Product 10": 2}
order_19 = {"Product 11": 2, "Product 12": 2, "Product 13": 2, "Product 14": 2, "Product 15": 2}
order_20 = {"Product 16": 2, "Product 17": 2, "Product 18": 2, "Product 19": 2, "Product 20": 2}

orders = [order_1, order_2, order_3, order_4, order_5,
          order_6, order_7, order_8, order_9, order_10,
          order_11, order_12, order_13, order_14, order_15,
          order_16, order_17, order_18, order_19, order_20]

manager_1.assign_order(orders.pop(0))
manager_2.assign_order(orders.pop(0))
manager_3.assign_order(orders.pop(0))
manager_4.assign_order(orders.pop(0))

for _ in range(10000):
    random.shuffle(agents)      # movimiento aleatorio tiende a ser como si fueran simultáneos
    random.shuffle(managers)
    for agent in agents:
        action = agent.tick(world.perceive(agent.id))
        ok = world.step(agent.id, action)
        agent.feedback(ok)
    for manager in managers:
        manager.tick()
        if manager.finished_at is not None:
            if len(orders) > 0:
                manager.assign_order(orders.pop(0))
    network.deliver()            # entrega los mensajes enviados durante este tick
    world.render(pause=0.01, agents=agents, managers=managers)
    if all(m.finished_at is not None for m in managers):
        print(f"Battery levels: {', '.join(str(a.battery) for a in agents)}")
        break
plt.show()