// Only affect the app that explicitly enables this layer. The Android export
// picks its 1.5x desktop multiplier on Linux, even on the Quest's Adreno 650.
#include <openxr/openxr_loader_negotiation.h>
#include <stdlib.h>
#include <string.h>

static PFN_xrGetInstanceProcAddr next_proc;
static PFN_xrEnumerateViewConfigurationViews next_views;

static XrResult views(XrInstance instance, XrSystemId system, XrViewConfigurationType type,
                      uint32_t capacity, uint32_t *count, XrViewConfigurationView *out)
{
    XrResult result = next_views(instance, system, type, capacity, count, out);
    const char *setting = getenv("TEMPO_PERCENT");
    int percent = setting ? atoi(setting) : 100;
    if (result == XR_SUCCESS && out && capacity && percent >= 20 && percent < 100) {
        for (uint32_t i = 0; i < *count; ++i) {
            out[i].recommendedImageRectWidth = out[i].recommendedImageRectWidth * percent / 100;
            out[i].recommendedImageRectHeight = out[i].recommendedImageRectHeight * percent / 100;
        }
    }
    return result;
}

static XrResult proc(XrInstance instance, const char *name, PFN_xrVoidFunction *fn)
{
    XrResult result = next_proc(instance, name, fn);
    if (result == XR_SUCCESS && !strcmp(name, "xrEnumerateViewConfigurationViews")) {
        next_views = (PFN_xrEnumerateViewConfigurationViews)*fn;
        *fn = (PFN_xrVoidFunction)views;
    }
    return result;
}

static XrResult create(const XrInstanceCreateInfo *info, const XrApiLayerCreateInfo *layers,
                       XrInstance *instance)
{
    XrApiLayerCreateInfo child = *layers;
    next_proc = layers->nextInfo->nextGetInstanceProcAddr;
    child.nextInfo = layers->nextInfo->next;
    return layers->nextInfo->nextCreateApiLayerInstance(info, &child, instance);
}

XRAPI_ATTR XrResult XRAPI_CALL xrNegotiateLoaderApiLayerInterface(
    const XrNegotiateLoaderInfo *loader, const char *name, XrNegotiateApiLayerRequest *request)
{
    if (loader->minInterfaceVersion > 1 || loader->maxInterfaceVersion < 1 ||
        strcmp(name, "XR_APILAYER_LOCAL_tempo_scale"))
        return XR_ERROR_INITIALIZATION_FAILED;
    request->layerInterfaceVersion = 1;
    request->layerApiVersion = XR_MAKE_VERSION(1, 1, 0);
    request->getInstanceProcAddr = proc;
    request->createApiLayerInstance = create;
    return XR_SUCCESS;
}
