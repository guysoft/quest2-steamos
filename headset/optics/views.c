// App-local OpenXR layer. Log the actual projection views Godot submits,
// before SteamVR's warp. All experimental changes are inside the scene.
#include <openxr/openxr_loader_negotiation.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static PFN_xrGetInstanceProcAddr next_proc;
static PFN_xrEnumerateViewConfigurationViews next_views;
static PFN_xrEndFrame next_end;

static XrResult views(XrInstance instance, XrSystemId system, XrViewConfigurationType type,
                      uint32_t capacity, uint32_t *count, XrViewConfigurationView *out)
{
    XrResult result = next_views(instance, system, type, capacity, count, out);
    if (result == XR_SUCCESS && capacity && out) {
        for (uint32_t i = 0; i < *count; ++i) {
            out[i].recommendedImageRectWidth = out[i].recommendedImageRectWidth * 52 / 100;
            out[i].recommendedImageRectHeight = out[i].recommendedImageRectHeight * 52 / 100;
        }
    }
    return result;
}

static XrResult end_frame(XrSession session, const XrFrameEndInfo *info)
{
    static unsigned frame;
    XrResult result = next_end(session, info);
    if (++frame % 4 || !info) return result;
    for (uint32_t i = 0; i < info->layerCount; ++i) {
        if (info->layers[i]->type != XR_TYPE_COMPOSITION_LAYER_PROJECTION) continue;
        const XrCompositionLayerProjection *layer = (const void *)info->layers[i];
        if (layer->viewCount != 2) continue;
        struct timespec now;
        clock_gettime(CLOCK_REALTIME, &now);
        for (int eye = 0; eye < 2; ++eye) {
            const XrCompositionLayerProjectionView *v = &layer->views[eye];
            XrVector3f p = v->pose.position;
            XrQuaternionf q = v->pose.orientation;
            XrFovf f = v->fov;
            dprintf(8, "%ld.%09ld,%ld,%u,%d,%d,%.6f,%.6f,%.6f,%.7f,%.7f,%.7f,%.7f,"
                    "%.6f,%.6f,%.6f,%.6f,%d,%d\n",
                    now.tv_sec, now.tv_nsec, (long)info->displayTime, frame, result, eye,
                    p.x,p.y,p.z,q.x,q.y,q.z,q.w,f.angleLeft,f.angleRight,f.angleUp,f.angleDown,
                    v->subImage.imageRect.extent.width,v->subImage.imageRect.extent.height);
        }
    }
    return result;
}

static XrResult proc(XrInstance instance, const char *name, PFN_xrVoidFunction *fn)
{
    XrResult result = next_proc(instance, name, fn);
    if (result != XR_SUCCESS || !*fn) return result;
    if (!strcmp(name, "xrEndFrame")) {
        next_end = (PFN_xrEndFrame)*fn;
        *fn = (PFN_xrVoidFunction)end_frame;
    } else if (!strcmp(name, "xrEnumerateViewConfigurationViews")) {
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
        strcmp(name, "XR_APILAYER_LOCAL_optics")) return XR_ERROR_INITIALIZATION_FAILED;
    request->layerInterfaceVersion = 1;
    request->layerApiVersion = XR_MAKE_VERSION(1, 1, 0);
    request->getInstanceProcAddr = proc;
    request->createApiLayerInstance = create;
    return XR_SUCCESS;
}
