import numpy as np
import time
import ValueFunction
import FinancialComponents
import Policy
import ClientHelper


class ValueFunctionCalculator:

    def __init__(self, money_lower_bound, money_upper_bound, portfolios, step, simulation_number):
        # You could probably add a couple of asserts to make sure the input is valid.
        self.step = step
        self.simulation_number = simulation_number
        self.money_lower_bound = money_lower_bound
        self.money_upper_bound = money_upper_bound
        self.portfolios = portfolios
        self.financial_components = FinancialComponents.FinancialComponents()
        self.caches = {}
        return

    # The computed states are only valid for one horizon and target, so clients share them only if both match.
    def select_caches(self, client):
        key = (client.retirement_age, client.target_money)
        if key not in self.caches:
            value_function = ValueFunction.ValueFunction(
                self.money_lower_bound, self.money_upper_bound, self.step, client.retirement_age, client.target_money)
            self.caches[key] = (value_function, Policy.Policy(), {})
        self.value_function, self.policy, self.action_values = self.caches[key]
        return

    def populate_value_function(self, client):  # The name is incorrect. It does more than it claims.
        self.select_caches(client)
        client_helper_list = list()

        start = time.time()
        initial_money = client.initial_balance + client.get_contribution(client.start_age)
        age = client.start_age
        for portfolio in range(1, len(self.portfolios) + 1):
            client_helper_list.append(self.get_or_compute_value_function(age, initial_money, portfolio, client))
        end = time.time()
        print(f"For age: {age}, the execution time was {(end - start) / 60} minutes")

        return client_helper_list

    def get_or_compute_value_function(self, age, money, portfolio, client):
        money = self.financial_components.round_down(money, self.money_lower_bound, self.money_upper_bound, self.step)  # Huge optimization
        value = self.value_function.get_value_function(age, money, portfolio)

        if value == 0:
            client_helper = self.simulate_value_function(
                age,
                money,
                portfolio,
                client.get_contribution(age),
                client)
        else:
            if age == client.retirement_age:
                client_helper = ClientHelper.ClientHelper(age, money, portfolio, value, None)
            else:
                # Fetch client helper from a map or something
                client_helper = self.value_function.get_client_helper(age, money, portfolio)
        return client_helper

    def simulate_value_function(self, age, money, portfolio, contribution, client):
        # The previous, same, and next portfolios, without the ones that don't exist.
        actions = [p for p in range(portfolio - 1, portfolio + 2) if 1 <= p <= len(self.portfolios)]
        results = [self.get_or_compute_action_value(age, money, action, contribution, client) for action in actions]

        # Set the value function and policy
        largest_value_index = np.argmax([value for value, _ in results])
        max_value, monies_average = results[largest_value_index]
        self.value_function.set_value_function(age, money, max_value, portfolio)

        chosen_portfolio = actions[largest_value_index]
        self.policy.set_policy(age, money, portfolio, chosen_portfolio)

        # Set the client helper.
        max_value_ref = self.get_or_compute_value_function(age + 1, monies_average, chosen_portfolio, client)
        client_helper = ClientHelper.ClientHelper(age, money, chosen_portfolio, max_value, max_value_ref)

        # cache it
        self.value_function.set_client_helper(age, money, client_helper, portfolio)
        return client_helper

    # The average value and average money after a year in the chosen portfolio. Next year's choice is made inside the
    # expectation, after this year's return is known. It doesn't depend on the portfolio the client comes from.
    def get_or_compute_action_value(self, age, money, chosen_portfolio, contribution, client):
        key = (age, money, chosen_portfolio)
        if key not in self.action_values:
            values = 0
            monies = 0
            for i in range(self.simulation_number):
                portfolio_return = self.portfolios[chosen_portfolio - 1].sample_return()  # portfolios are one-based, hence the - 1
                total_money = np.floor(money * (1 + portfolio_return) + contribution)
                monies += total_money
                values += self.get_or_compute_value_function(age + 1, total_money, chosen_portfolio, client).value

            self.action_values[key] = (round(values / self.simulation_number, 2), monies / self.simulation_number)
        return self.action_values[key]
