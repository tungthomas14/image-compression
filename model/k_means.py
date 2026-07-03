import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np

from utils import kMeans_init_centroids, run_kMeans

# Load an image of a bird
image_path = Path(__file__).with_name('bird_small.png')
original_img = plt.imread(image_path)

# Visualizing the image
# plt.imshow(original_img)
# plt.axis('off')
# plt.show()

# print("Shape of original_img is:", original_img.shape)

# Divide by 255 so that all values are in the range 0 - 1 (not needed for PNG files)
# original_img = original_img / 255

# Reshape the image into an m x channels matrix where m = number of pixels
# (in this case m = 128 x 128 = 16384)
# Each row will contain the pixel channel values
# This gives us our dataset matrix X_img that we will use K-Means on.

num_channels = original_img.shape[2]
X_img = np.reshape(original_img, (original_img.shape[0] * original_img.shape[1], num_channels))

# Run your K-Means algorithm on this data
# You should try different values of K and max_iters here
K = 16
max_iters = 10

# Using the function you have implemented above. 
initial_centroids = kMeans_init_centroids(X_img, K)

# Run K-Means - this can take a couple of minutes depending on K and max_iters
centroids, idx = run_kMeans(X_img, initial_centroids, max_iters)

# print("Shape of idx:", idx.shape)
# print("Closest centroid for the first five elements:", idx[:5])

# Replace each pixel with the color of the closest centroid
X_recovered = centroids[idx, :] 

# Reshape image into proper dimensions
X_recovered = np.reshape(X_recovered, original_img.shape) 

# Display original image
fig, ax = plt.subplots(1,2, figsize=(16,16))
plt.axis('off')

ax[0].imshow(original_img)
ax[0].set_title('Original')
ax[0].set_axis_off()


# Display compressed image
ax[1].imshow(X_recovered)
ax[1].set_title('Compressed with %d colours'%K)
ax[1].set_axis_off()

plt.tight_layout()
plt.savefig(Path(__file__).with_name('compressed_result.png'), bbox_inches='tight')
plt.show()
