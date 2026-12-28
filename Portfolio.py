import numpy as np
import numpy.random as nr

EPS = 0.0001
DRAWS_PER_BATCH = 1000


class Portfolio:

    # The means and covariance matrix should be normal and not log based.
    def __init__(self, weights, means, covariance_matrix, fees):
        assert np.sum(weights) > 1 - EPS
        assert np.sum(weights) < 1 + EPS

        self.weights = weights
        self.means = means
        self.covariance_matrix = covariance_matrix
        self.fees = fees
        self.normal_draws = self.generate_normal_draws()

        return

    # Numpy factorises the covariance matrix on every call, so draw a batch per call and hand the draws out one by one.
    def generate_normal_draws(self):
        while True:
            yield from nr.multivariate_normal(self.means, self.covariance_matrix, size=DRAWS_PER_BATCH)

    # The sampled return is log based, round 3 decimal points.
    def sample_return(self):
        multivariate_normal = next(self.normal_draws)
        multivariate_log_normal = np.exp(multivariate_normal) - 1

        # The management fee is charged on assets, so it comes off the return level.
        returns = round(np.dot(self.weights, multivariate_log_normal) - self.fees, 3)
        return returns
