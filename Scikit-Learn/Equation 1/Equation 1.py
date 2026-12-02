# Equation 1
# Y=10A+2B+3C.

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

    # Calculate output using the equation
    op = (10*a) + (2*b) + (3*c)

    # Append inputs and outputs
    TRAIN_INPUT.append([a, b, c])
    TRAIN_OUTPUT.append(op)

# Create Linear Regression model
predictor = LinearRegression(n_jobs=-1)

# Train the model
predictor.fit(X=TRAIN_INPUT, y=TRAIN_OUTPUT)

# Create testing dataset
X_TEST = [[10, 20, 30]]

# Predict the output
outcome = predictor.predict(X=X_TEST)

# Get coefficients
coefficients = predictor.coef_

# Display results using string formatting
print("Outcome: {}".format(outcome))
print("Coefficients: {}".format(coefficients))
