/* Build-integration smoke entry point, not a defect benchmark.
 * The libpng implementation is compiled from its untouched upstream checkout.
 * Internal structures are initialized here only to exercise basic getters.
 */
#include "pngpriv.h"

int main(void)
{
    png_struct png = {0};
    png_info info = {0};
    png_uint_32 width;
    png_uint_32 height;
    png_size_t rowbytes;
    png_uint_32 valid;

    info.width = 640;
    info.height = 480;
    info.rowbytes = 1920;
    info.bit_depth = 8;
    info.color_type = PNG_COLOR_TYPE_RGB;

    width = png_get_image_width(&png, &info);
    height = png_get_image_height(&png, &info);
    rowbytes = png_get_rowbytes(&png, &info);
    valid = png_get_valid(&png, &info, PNG_INFO_PLTE);
    return width == 640 && height == 480 && rowbytes == 1920 && valid == 0
        ? 0 : 1;
}
