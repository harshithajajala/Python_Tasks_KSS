#  Equation:7a+3b+4c+9d

# Import required libraries
from random import randint
from sklearn.linear_model import LinearRegression

# Define training dataset limits
TRAIN_SET_LIMIT = 1000
TRAIN_SET_COUNT = 100

# Create empty lists for training inputs and outputs
TRAIN_INPUT = list()
TRAIN_OUTPUT = list()

# Generate training dataset
for i in range(TRAIN_SET_COUNT):

    # Generate random input values
    a = randint(0, TRAIN_SET_LIMIT)
    b = randint(0, TRAIN_SET_LIMIT)
    c = randint(0, TRAIN_SET_LIMIT)
    d = randint(0, TRAIN_SET_LIMIT)

    # Calculate output using the given equation
    op = (7*a) + (3*b) + (4*c) + (9*d)

    # Append inputs and outputs
    TRAIN_INPUT.append([a, b, c, d])
    TRAIN_OUTPUT.append(op)

# Create Linear Regression model
predictor = LinearRegression(n_jobs=-1)

# Train the model
predictor.fit(X=TRAIN_INPUT, y=TRAIN_OUTPUT)

# Create testing input
X_TEST = [[10, 20, 30, 40]]

# Predict the output
outcome = predictor.predict(X=X_TEST)

# Get coefficients
coefficients = predictor.coef_

# Display results
print("Outcome: {}".format(outcome))
print("Coefficients: {}".format(coefficients))
