# Example Images for Avatar Upload

**IMPORTANT**: Place your example face images in `Wav2Lip/frontend/public/assets/examples/` (not in this src folder).

The images should be named as follows:

- `example1.jpg`
- `example2.jpg`
- `example3.jpg`
- `example4.jpg`

## Requirements:
- Images should be in JPG format
- Recommended size: 256x256 pixels or larger
- Images should contain clear face photos suitable for Wav2Lip processing
- File names must match exactly as referenced in the code

## How it works:
- Users can click on these example images instead of uploading their own
- The selected example image will be used as the avatar for video generation
- The images are served from `/assets/examples/` path in the frontend

## Adding more examples:
To add more example images:
1. Add the image file to `Wav2Lip/frontend/public/assets/examples/`
2. Update the `exampleImages` array in `AvatarInterface.js` with the new image details
3. Update the path to match your image filename

## Current Status:
- ✅ Directory created: `Wav2Lip/frontend/public/assets/examples/`
- ⏳ Add your example images to this folder
- ⏳ Restart your React development server if needed
