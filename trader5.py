import json
from typing import Any
import numpy as np
import math
from statistics import NormalDist

from datamodel import Listing, Observation, Order, OrderDepth, ProsperityEncoder, Symbol, Trade, TradingState


class Logger:
    def __init__(self) -> None:
        self.logs = ""
        self.max_log_length = 3750

    def print(self, *objects: Any, sep: str = " ", end: str = "\n") -> None:
        self.logs += sep.join(map(str, objects)) + end

    def flush(self, state: TradingState, orders: dict[Symbol, list[Order]], conversions: int, trader_data: str) -> None:
        base_length = len(
            self.to_json(
                [
                    self.compress_state(state, ""),
                    self.compress_orders(orders),
                    conversions,
                    "",
                    "",
                ]
            )
        )

        # We truncate state.traderData, trader_data, and self.logs to the same max. length to fit the log limit
        max_item_length = (self.max_log_length - base_length) // 3

        print(
            self.to_json(
                [
                    self.compress_state(state, self.truncate(state.traderData, max_item_length)),
                    self.compress_orders(orders),
                    conversions,
                    self.truncate(trader_data, max_item_length),
                    self.truncate(self.logs, max_item_length),
                ]
            )
        )

        self.logs = ""

    def compress_state(self, state: TradingState, trader_data: str) -> list[Any]:
        return [
            state.timestamp,
            trader_data,
            self.compress_listings(state.listings),
            self.compress_order_depths(state.order_depths),
            self.compress_trades(state.own_trades),
            self.compress_trades(state.market_trades),
            state.position,
            self.compress_observations(state.observations),
        ]

    def compress_listings(self, listings: dict[Symbol, Listing]) -> list[list[Any]]:
        compressed = []
        for listing in listings.values():
            compressed.append([listing.symbol, listing.product, listing.denomination])

        return compressed

    def compress_order_depths(self, order_depths: dict[Symbol, OrderDepth]) -> dict[Symbol, list[Any]]:
        compressed = {}
        for symbol, order_depth in order_depths.items():
            compressed[symbol] = [order_depth.buy_orders, order_depth.sell_orders]

        return compressed

    def compress_trades(self, trades: dict[Symbol, list[Trade]]) -> list[list[Any]]:
        compressed = []
        for arr in trades.values():
            for trade in arr:
                compressed.append(
                    [
                        trade.symbol,
                        trade.price,
                        trade.quantity,
                        trade.buyer,
                        trade.seller,
                        trade.timestamp,
                    ]
                )

        return compressed

    def compress_observations(self, observations: Observation) -> list[Any]:
        conversion_observations = {}
        for product, observation in observations.conversionObservations.items():
            conversion_observations[product] = [
                observation.bidPrice,
                observation.askPrice,
                observation.transportFees,
                observation.exportTariff,
                observation.importTariff,
                observation.sugarPrice,
                observation.sunlightIndex,
            ]

        return [observations.plainValueObservations, conversion_observations]

    def compress_orders(self, orders: dict[Symbol, list[Order]]) -> list[list[Any]]:
        compressed = []
        for arr in orders.values():
            for order in arr:
                compressed.append([order.symbol, order.price, order.quantity])

        return compressed

    def to_json(self, value: Any) -> str:
        return json.dumps(value, cls=ProsperityEncoder, separators=(",", ":"))

    def truncate(self, value: str, max_length: int) -> str:
        lo, hi = 0, min(len(value), max_length)
        out = ""

        while lo <= hi:
            mid = (lo + hi) // 2

            candidate = value[:mid]
            if len(candidate) < len(value):
                candidate += "..."

            encoded_candidate = json.dumps(candidate)

            if len(encoded_candidate) <= max_length:
                out = candidate
                lo = mid + 1
            else:
                hi = mid - 1

        return out


logger = Logger()

DYNAMIC_SYMBOL = "ASH_COATED_OSMIUM"
LINEAR_SYMBOL = "INTARIAN_PEPPER_ROOT"
HYDRO_SYMBOL = "HYDROGEL_PACK"
OPTION_UNDERLYING_SYMBOL = "VELVETFRUIT_EXTRACT"
OPTION_SYMBOLS = [
    "VEV_4000", "VEV_4500",
    "VEV_5000", "VEV_5100", "VEV_5200", "VEV_5300", "VEV_5400", "VEV_5500",
    "VEV_6000", "VEV_6500",
]
OPTION_MAKING = ["VELVETFRUIT_EXTRACT","VEV_5000", "VEV_5100", "VEV_5200", "VEV_5300", "VEV_5400"]
OPTION_STARTING_FAIRS = {
    "VELVETFRUIT_EXTRACT": 5250.10,
    "VEV_5000": 255.02,
    "VEV_5100": 166.81,
    "VEV_5200": 95.55,
    "VEV_5300": 46.76,
    "VEV_5400": 15.95,
}

POS_LIMITS = {
    DYNAMIC_SYMBOL: 80,
    LINEAR_SYMBOL: 80,
    OPTION_UNDERLYING_SYMBOL: 200,
    **{os: 300 for os in OPTION_SYMBOLS},
    HYDRO_SYMBOL: 200,

}

LONG, NEUTRAL, SHORT = 1, 0, -1

DAY = 0              # update each competition day: 0, 1, or 2
DAYS_PER_YEAR = 365
_N = NormalDist()

IV_SCALPING_THR = 0.15
IV_SCALPING_WINDOW = 15
THEO_NORM_WINDOW = 50

LOW_VEGA_THR_ADJ = 0.5
THR_OPEN, THR_CLOSE = 0.2, -0.1

FASTAVG = 20
SLOWAVG = 100

ZSCORE_PERIOD = 100    # Number of ticks to calculate Mean and StdDev
SMOOTHING_PERIOD = 20  # Number of Z-scores to average together to prevent noise
Z_THRESHOLD = 1.8

INFORMED_TRADER_ID = "Mark 14"


class ProductTrader:

    def __init__(self, name, state, new_trader_data, product_group=None):

        self.orders = []

        self.name = name
        self.state = state
        #self.prints = prints
        self.new_trader_data = new_trader_data
        self.product_group = name if product_group is None else product_group

        self.last_traderData = self.get_last_traderData()

        self.position_limit = POS_LIMITS.get(self.name, 0)
        self.initial_position = self.state.position.get(self.name, 0) # position at beginning of round

        self.expected_position = self.initial_position # update this if you expect a certain change in position e.g. to already hedge


        self.mkt_buy_orders, self.mkt_sell_orders = self.get_order_depth()
        self.bid_wall, self.wall_mid, self.ask_wall = self.get_walls()
        self.best_bid, self.best_ask = self.get_best_bid_ask()

        self.max_allowed_buy_volume, self.max_allowed_sell_volume = self.get_max_allowed_volume() # gets updated when order created
        self.total_mkt_buy_volume, self.total_mkt_sell_volume = self.get_total_market_buy_sell_volume()

    def get_last_traderData(self):
                        
        last_traderData = {}
        try:
            if self.state.traderData != '':
                last_traderData = json.loads(self.state.traderData)
        except: self.log("ERROR", 'td')

        return last_traderData


    def get_best_bid_ask(self):

        best_bid = best_ask = None

        try:
            if len(self.mkt_buy_orders) > 0:
                best_bid = max(self.mkt_buy_orders.keys())
            if len(self.mkt_sell_orders) > 0:
                best_ask = min(self.mkt_sell_orders.keys())
        except: pass

        return best_bid, best_ask


    def get_walls(self):

        bid_wall = wall_mid = ask_wall = None

        try: bid_wall = min([x for x,_ in self.mkt_buy_orders.items()])
        except: pass
        
        try: ask_wall = max([x for x,_ in self.mkt_sell_orders.items()])
        except: pass

        try: wall_mid = (bid_wall + ask_wall) / 2
        except: pass

        return bid_wall, wall_mid, ask_wall
    
    def get_total_market_buy_sell_volume(self):

        market_bid_volume = market_ask_volume = 0

        try:
            market_bid_volume = sum([v for p, v in self.mkt_buy_orders.items()])
            market_ask_volume = sum([v for p, v in self.mkt_sell_orders.items()])
        except: pass

        return market_bid_volume, market_ask_volume
    

    def get_max_allowed_volume(self):
        max_allowed_buy_volume = self.position_limit - self.initial_position
        max_allowed_sell_volume = self.position_limit + self.initial_position
        return max_allowed_buy_volume, max_allowed_sell_volume

    def get_order_depth(self):

        order_depth, buy_orders, sell_orders = {}, {}, {}

        try: order_depth: OrderDepth = self.state.order_depths[self.name]
        except: pass
        try: buy_orders = {bp: abs(bv) for bp, bv in sorted(order_depth.buy_orders.items(), key=lambda x: x[0], reverse=True)}
        except: pass
        try: sell_orders = {sp: abs(sv) for sp, sv in sorted(order_depth.sell_orders.items(), key=lambda x: x[0])}
        except: pass

        return buy_orders, sell_orders
    

    def bid(self, price, volume, logging=False):
        abs_volume = min(abs(int(volume)), self.max_allowed_buy_volume)
        order = Order(self.name, int(price), abs_volume)
        if logging: self.log("BUYO", {"p":price, "s":self.name, "v":int(volume)}, product_group='ORDERS')
        self.max_allowed_buy_volume -= abs_volume
        self.orders.append(order)

    def ask(self, price, volume, logging=False):
        abs_volume = min(abs(int(volume)), self.max_allowed_sell_volume)
        order = Order(self.name, int(price), -abs_volume)
        if logging: self.log("SELLO", {"p":price, "s":self.name, "v":int(volume)}, product_group='ORDERS')
        self.max_allowed_sell_volume -= abs_volume
        self.orders.append(order)
    
    def log(self, kind, message, product_group=None):
        return
        if product_group is None: product_group = self.product_group

        if product_group == 'ORDERS':
            group = self.prints.get(product_group, [])
            group.append({kind: message})
        else:
            group = self.prints.get(product_group, {})
            group[kind] = message

        self.prints[product_group] = group
    def check_for_informed(self):

        informed_direction, informed_bought_ts, informed_sold_ts = NEUTRAL, None, None
        

        informed_bought_ts, informed_sold_ts = self.last_traderData.get(self.name, [None, None])

        trades = self.state.market_trades.get(self.name, []) + self.state.own_trades.get(self.name, [])

        for trade in trades:
            if trade.buyer == INFORMED_TRADER_ID:
                informed_bought_ts = trade.timestamp
            if trade.seller == INFORMED_TRADER_ID: 
                informed_sold_ts = trade.timestamp
            
        self.new_trader_data[self.name] = [informed_bought_ts, informed_sold_ts]

        informed_sold = informed_sold_ts is not None
        informed_bought = informed_bought_ts is not None

        if not informed_bought and not informed_sold:
            informed_direction = NEUTRAL

        elif not informed_bought and informed_sold:
            informed_direction = SHORT

        elif informed_bought and not informed_sold:
            informed_direction = LONG

        elif informed_bought and informed_sold:
            if informed_sold_ts > informed_bought_ts:
                informed_direction = SHORT
            elif informed_sold_ts < informed_bought_ts:
                informed_direction = LONG
            else:
                informed_direction = NEUTRAL

        self.log('TD', self.new_trader_data[self.name])
        self.log('ID', informed_direction)

        return informed_direction, informed_bought_ts, informed_sold_ts

    def get_orders(self):
        # overwrite this in each trader
        return {}
    
class DynamicTrader(ProductTrader):
    def __init__(self, state, new_trader_data):
        super().__init__(DYNAMIC_SYMBOL, state, new_trader_data)

    def get_orders(self):
        
        if self.wall_mid is not None:

            ##########################################################
            ####### 1. TAKING
            ##########################################################
            for sp, sv in self.mkt_sell_orders.items():
                if sp <= self.wall_mid - 1:
                    self.bid(sp, sv, logging=False)
                elif sp <= self.wall_mid and self.initial_position < 0:
                        volume = min(sv,  abs(self.initial_position))
                        self.bid(sp, volume, logging=False)

            for bp, bv in self.mkt_buy_orders.items():
                if bp >= self.wall_mid + 1:
                    self.ask(bp, bv, logging=False)
                elif bp >= self.wall_mid and self.initial_position > 0:
                        volume = min(bv,  self.initial_position)
                        self.ask(bp, volume, logging=False)

            ###########################################################
            ####### 2. MAKING
            ###########################################################
            bid_price = int(self.bid_wall + 1) # base case
            ask_price = int(self.ask_wall - 1) # base case

            # OVERBIDDING: overbid best bid that is still under the mid wall
            for bp, bv in self.mkt_buy_orders.items():
                overbidding_price = bp + 1
                if bv > 1 and overbidding_price < self.wall_mid:
                    bid_price = max(bid_price, overbidding_price)
                    break
                elif bp < self.wall_mid:
                    bid_price = max(bid_price, bp)
                    break

            # UNDERBIDDING: underbid best ask that is still over the mid wall
            for sp, sv in self.mkt_sell_orders.items():
                underbidding_price = sp - 1
                if sv > 1 and underbidding_price > self.wall_mid:
                    ask_price = min(ask_price, underbidding_price)
                    break
                elif sp > self.wall_mid:
                    ask_price = min(ask_price, sp)
                    break

            # POST ORDERS
            self.bid(bid_price, self.max_allowed_buy_volume-5)
            self.ask(ask_price, self.max_allowed_sell_volume-5)
        else: #ORDERBOOK IS ONE-SIDED
            if len(self.mkt_sell_orders) == 0 and len(self.mkt_buy_orders) != 0:
                self.bid(self.best_bid+1, self.max_allowed_buy_volume)
                self.ask(self.best_bid+108, self.max_allowed_sell_volume)
            elif len(self.mkt_buy_orders) == 0 and len(self.mkt_sell_orders) != 0:
                self.ask(self.best_ask-1, self.max_allowed_sell_volume)
                self.bid(self.best_ask-108, self.max_allowed_buy_volume)

        return {self.name: self.orders}

class LinearTrader(ProductTrader):
    def __init__(self, state, new_trader_data):
        super().__init__(LINEAR_SYMBOL, state, new_trader_data)

    def get_orders(self):
        if self.best_ask is not None:
            self.bid(self.best_ask, 3)
            self.bid(self.best_ask-2, 10)

        if len(self.mkt_sell_orders) == 0 and len(self.mkt_buy_orders) != 0:
            self.ask(self.best_bid+100, self.max_allowed_sell_volume)
        elif len(self.mkt_buy_orders) == 0 and len(self.mkt_sell_orders) != 0:
            self.bid(self.best_ask-100, self.max_allowed_buy_volume)
        return {self.name: self.orders}

class HydroTrader(ProductTrader):
    def __init__(self, state, new_trader_data):
        super().__init__(HYDRO_SYMBOL, state, new_trader_data)
        self.alpha = 0.005
        self.k = 5.0       # stronger skew to unwind positions built by signal trading
        self.base_edge = 2
        self.signal_close_offset = 6  # where we post the closing order after taking
        self.timestamps = [4400, 4500, 8100, 18700, 19200, 19500, 22300, 22500, 23900, 24500, 25600, 28400, 31300, 33900, 34200, 35100, 35500, 37100, 38400, 38600, 50700, 52300, 56200, 61300, 64800, 69000, 79900, 83500, 84900, 87100, 89800, 95200]

    def calculate_ema(self, td_key, value):
        if td_key not in self.last_traderData:
            self.new_trader_data[td_key] = value
            return value
        old_mean = self.last_traderData[td_key]
        new_mean = self.alpha * value + (1 - self.alpha) * old_mean
        self.new_trader_data[td_key] = new_mean
        return new_mean

    def get_orders(self):
        if self.wall_mid is None:
            return {self.name: self.orders}

        mid = 0.5 * self.best_bid + 0.5 * self.best_ask
        fairprice = self.calculate_ema("hydro_ema", mid)
        
        # --- 1. TAPE READING: Check for Mark 14 ---
        # First check own_trades: if we filled Mark 14's order ourselves last tick,
        # that trade will show up in market_trades with seller="" (not "SUBMISSION"),
        # causing a false signal and a loop. Suppress the signal in that case.
        own_trades_list = self.state.own_trades.get(self.name, [])
        we_bought_from_14 = any((t.seller if t.seller else "") == "Mark 14" for t in own_trades_list)
        we_sold_to_14 = any((t.buyer if t.buyer else "") == "Mark 14" for t in own_trades_list)

        recent_trades = self.state.market_trades.get(self.name, [])
        mark_14_traded_b = False
        mark_14_traded_s = False

        for trade in recent_trades:
            buyer = trade.buyer if trade.buyer else ""
            seller = trade.seller if trade.seller else ""

            if ("Mark 14" == buyer) and not we_sold_to_14:
                mark_14_traded_b = True
                break
            elif ("Mark 14" == seller) and not we_bought_from_14:
                mark_14_traded_s = True
        # --- THE VACUUM TRAP EXPLOIT ---
        # We need to know the volume of the best bid/ask to see if it's cheap to sweep
        top_bid_vol = self.mkt_buy_orders.get(self.best_bid, 0)
        top_ask_vol = self.mkt_sell_orders.get(self.best_ask, 0)
        
        trap_triggered = False

        # 1. Trapping a Downward Crash (Forcing Mark 38 to Sell low)
        # Only sweep if it costs us 3 volume or less, and we have room to buy the ensuing dump
        if top_bid_vol > 0 and top_bid_vol <= 15 and self.max_allowed_buy_volume >= 15 and mark_14_traded_s:
            # Step A: Place the Deep Trap (Catch the knife)
            self.bid(self.best_bid - 50, 15) 
            
            # Step B: Sweep the Top Book (Trigger Mark 14/38)
            # We sell into the top bid to clear it
            for bp, bv in self.mkt_buy_orders.items():
                self.ask(bp, bv) 
            trap_triggered = True

        # 2. Trapping an Upward Spike (Forcing Mark 38 to Buy high)
        # Only sweep if it costs us 3 volume or less, and we have room to sell
        elif top_ask_vol > 0 and top_ask_vol <= 15 and self.max_allowed_sell_volume >= 15 and mark_14_traded_b:
            # Step A: Place the Deep Trap (Catch the rocket)
            self.ask(self.best_ask + 50, 15) 
            
            # Step B: Sweep the Top Book
            # We buy the top ask to clear it
            for sp, sv in self.mkt_sell_orders.items():

                self.bid(sp, sv)
            trap_triggered = True

        # --- NORMAL MARKET MAKING (Fallback) ---
        # If we didn't trigger a trap this tick, we provide normal liquidity to unwind our profits
        if not trap_triggered and self.state.timestamp >= 5000:
            inventory_skew = self.k * (self.initial_position / self.position_limit)
            adjusted_fair = fairprice - inventory_skew
            
            final_bid = math.floor(adjusted_fair) - 2
            final_ask = math.ceil(adjusted_fair) + 2
            
            self.bid(final_bid, min(10, self.max_allowed_buy_volume))
            self.ask(final_ask, min(10, self.max_allowed_sell_volume))

        return {self.name: self.orders}

class OptionTrader:
    def __init__(self, state, new_trader_data):
        self.options = [ProductTrader(os, state, new_trader_data, product_group='OPTION') for os in OPTION_SYMBOLS]
        self.underlying = ProductTrader(OPTION_UNDERLYING_SYMBOL, state, new_trader_data, product_group='OPTION')
        self.state = state
        self.last_traderData = self.underlying.last_traderData
        self.new_trader_data = new_trader_data
        self.alpha = 0.0002

        #self.indicators = self.calculate_indicators()

    def get_option_values(self, S, K, TTE):
        def bs_call(S, K, TTE, s, r=0):        
            d1 = (math.log(S/K) + (r + 0.5 * s**2) * TTE) / (s * TTE**0.5)
            d2 = d1 - s * TTE**0.5
            return S * _N.cdf(d1) - K * math.exp(-r * TTE) * _N.cdf(d2), _N.cdf(d1)

        def bs_vega(S, K, TTE, s, r=0):
            d1 = (math.log(S/K) + (r + 0.5*s**2) * TTE) / (s * TTE**0.5)
            return S * _N.pdf(d1) * TTE**0.5

        def get_iv(St, K, TTE):
            m_t_k = np.log(K/St) / TTE**0.5
            coeffs = [ 0.14443631 ,-0.00569976,  0.2404446] # from the fitted vol smile
            iv = np.poly1d(coeffs)(m_t_k)
            return iv

        iv = get_iv(S, K, TTE)
        bs_call_value, delta = bs_call(S, K, TTE, iv)
        vega = bs_vega(S, K, TTE, iv)
        return bs_call_value, delta, vega
    
    def calculate_ema(self, td_key, value, starting_value=9990.81):
        if td_key not in self.last_traderData:
            new_mean = self.alpha * value + (1 - self.alpha) * starting_value
            self.new_trader_data[td_key] = new_mean
            return new_mean

        old_mean = self.last_traderData[td_key]
        new_mean = self.alpha * value + (1 - self.alpha) * old_mean
        self.new_trader_data[td_key] = new_mean
        return new_mean

    def calculate_indicators(self):
        indicators = {
            'switch_means': {},
            'mean_theo_diffs': {},
            'current_theo_diffs': {},
            'deltas': {},
            'vegas': {},
        }
        for option in self.options:
            k = int(option.name.split('_')[-1])

            if option.wall_mid is None:
                if option.ask_wall is not None:
                    option.wall_mid = option.ask_wall - 0.5
                    option.bid_wall = option.ask_wall - 1
                    option.best_bid = option.ask_wall - 1
                elif option.bid_wall is not None:
                    option.wall_mid = option.bid_wall + 0.5
                    option.ask_wall = option.bid_wall + 1
                    option.best_ask = option.bid_wall + 1

            if option.wall_mid is not None:
                tte = 1 - (DAYS_PER_YEAR - 8 + DAY + self.state.timestamp // 100 / 10_000) / DAYS_PER_YEAR
                underlying = self.underlying.best_bid * 0.5 + self.underlying.best_ask * 0.5
                option_theo, option_delta, option_vega = self.get_option_values(underlying, k, tte)
                
                option_theo_diff = option.wall_mid - option_theo
                indicators['current_theo_diffs'][option.name] = option_theo_diff
                indicators['deltas'][option.name] = option_delta
                indicators['vegas'][option.name] = option_vega

                new_mean_diff = self.calculate_ema(f'{option.name}_theo_diff', THEO_NORM_WINDOW, option_theo_diff)
                indicators['mean_theo_diffs'][option.name] = new_mean_diff

                new_mean_avg_dev = self.calculate_ema(f'{option.name}_avg_devs', IV_SCALPING_WINDOW, abs(option_theo_diff - new_mean_diff))
                indicators['switch_means'][option.name] = new_mean_avg_dev
                
        return indicators
    
    def get_orders(self):
        out = {}

        if self.underlying.best_bid is not None and self.underlying.best_ask is not None:
            mid = 0.5 * self.underlying.best_bid + 0.5 * self.underlying.best_ask
            updated_fair = self.calculate_ema(self.underlying.name, mid, OPTION_STARTING_FAIRS[self.underlying.name])

        if False and self.underlying.best_bid is not None and self.underlying.best_ask is not None and self.state.timestamp >= 5000:
            inventory_offset = 2.0 * (self.underlying.initial_position / self.underlying.position_limit)
            adjusted_fair = updated_fair - inventory_offset
            bid_price = math.floor(adjusted_fair) - 3
            ask_price = math.ceil(adjusted_fair) + 3
            self.underlying.bid(bid_price, min(10, self.underlying.max_allowed_buy_volume))
            self.underlying.ask(ask_price, min(10, self.underlying.max_allowed_sell_volume))
            out[self.underlying.name] = self.underlying.orders
        for option in self.options:
            if(option.name == "VEV_4500" and option.wall_mid is not None):
                bid_price = int(option.bid_wall + 1) # base case
                ask_price = int(option.ask_wall - 1) # base case

                # OVERBIDDING: overbid best bid that is still under the mid wall
                for bp, bv in option.mkt_buy_orders.items():
                    overbidding_price = bp + 1
                    if bv > 1 and overbidding_price < option.wall_mid:
                        bid_price = max(bid_price, overbidding_price)
                        break
                    elif bp < option.wall_mid:
                        bid_price = max(bid_price, bp)
                        break

                # UNDERBIDDING: underbid best ask that is still over the mid wall
                for sp, sv in option.mkt_sell_orders.items():
                    underbidding_price = sp - 1
                    if sv > 1 and underbidding_price > option.wall_mid:
                        ask_price = min(ask_price, underbidding_price)
                        break
                    elif sp > option.wall_mid:
                        ask_price = min(ask_price, sp)
                        break

                # POST ORDERS
                option.bid(bid_price, option.max_allowed_buy_volume-5)
                option.ask(ask_price, option.max_allowed_sell_volume-5)
                out[option.name] = option.orders
            else:
                break
            if option.name in OPTION_MAKING and option.best_bid is not None and option.best_ask is not None:
                mid = 0.5 * option.best_bid + 0.5 * option.best_ask
                updated_fair = self.calculate_ema(option.name, mid, OPTION_STARTING_FAIRS[option.name])

                if self.state.timestamp >= 5000:
                    inventory_offset = 2.0 * (option.initial_position / option.position_limit)
                    adjusted_fair = updated_fair - inventory_offset
                    bid_price = math.floor(adjusted_fair) - 3
                    ask_price = math.ceil(adjusted_fair) + 3
                    option.bid(bid_price, min(10, option.max_allowed_buy_volume))
                    option.ask(ask_price, min(10, option.max_allowed_sell_volume))
                    out[option.name] = option.orders
        return out


class Trader:

    def bid(self):
        return 15
    

    def run(self, state: TradingState):
        result:dict[str,list[Order]] = {}
        new_trader_data = {}
        product_traders = {
            DYNAMIC_SYMBOL: DynamicTrader,
            LINEAR_SYMBOL: LinearTrader,
            OPTION_UNDERLYING_SYMBOL: OptionTrader,
            HYDRO_SYMBOL: HydroTrader,
        }
        result, conversions = {}, 0
        for symbol, product_trader in product_traders.items():
            if symbol in state.order_depths:

                trader = product_trader(state, new_trader_data)
                result.update(trader.get_orders())
                continue

        try: final_trader_data = json.dumps(new_trader_data)
        except: final_trader_data = ''
        logger.flush(state, result, conversions, final_trader_data)
        return result, conversions, final_trader_data
