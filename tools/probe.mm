// macOS CLI probe, build on macOS with a supported Xcode and SDK >= 11.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <Availability.h>
#include <cstdio>
int main() {
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        NSOperatingSystemVersion os = NSProcessInfo.processInfo.operatingSystemVersion;
        NSString *osVersion = [NSString stringWithFormat:@"%ld.%ld.%ld", (long)os.majorVersion, (long)os.minorVersion, (long)os.patchVersion];
        long sdk = __MAC_OS_X_VERSION_MAX_ALLOWED;
        NSMutableDictionary *facts = [@{
            @"schema_version":@1, @"request":@"memoryless-depth-attachment",
            @"platform":@"macOS", @"origin":@"macOS API and descriptor allocation probe",
            @"sdk_version":[NSString stringWithFormat:@"%ld.%ld.%ld",sdk/10000,(sdk/100)%100,sdk%100],
            @"os_version":osVersion,
            @"descriptor":@{@"pixel_format":@"depth32Float", @"samples":@1},
            @"apple_family_1":NSNull.null, @"sample_count_supported":NSNull.null,
            @"matching_attachment_allocated":NSNull.null
        } mutableCopy];
        if (device) {
            BOOL apple = [device supportsFamily:MTLGPUFamilyApple1];
            BOOL samples = [device supportsTextureSampleCount:1];
            facts[@"apple_family_1"]=@(apple); facts[@"sample_count_supported"]=@(samples);
            if (apple && samples) {
                MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatDepth32Float width:16 height:16 mipmapped:NO];
                desc.storageMode = MTLStorageModeMemoryless;
                desc.usage = MTLTextureUsageRenderTarget;
                id<MTLTexture> resource = [device newTextureWithDescriptor:desc];
                facts[@"matching_attachment_allocated"]=@(resource != nil);
            }
        }
        NSError *error=nil;
        NSData *bytes = [NSJSONSerialization dataWithJSONObject:facts options:0 error:&error];
        if (!bytes) return 2;
        if (std::fwrite(bytes.bytes,1,bytes.length,stdout)!=bytes.length) return 2;
        std::putchar('\n');
        return device ? 0 : 3;
    }
}
